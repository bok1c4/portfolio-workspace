# Spec: ask-boris

- Status: Approved 2026-12-04
- Brief: approved 2026-12-04
- Last updated: 2026-12-09
- Amended: 2026-12-04, changes S-1 to S-16 after an independent review,
  approved by the owner in chat. They add R-037 to R-045 and change R-001,
  R-003 to R-005, R-009, R-014, R-017, R-019 to R-023, R-026 to R-029,
  R-035, the eval plan, "Interfaces" and "Out of scope". The full text of
  each change and its reason is in docs/spec-amendments.md; 2026-12-04,
  change S-17, the form of the thresholds table and the move to stage B as
  a spec change, required by evals SPEC.md R-048, approved by the owner in
  chat; 2026-12-05, changes S-18 to S-24 from the review of the design,
  approved by the owner in chat. They add R-046 and change R-001, R-015,
  R-019, R-024, R-033, R-034, R-040, R-042, "Actors", the allowance
  arithmetic, "Interfaces" and the eval plan, and make C-006 version 0.3;
  2026-12-05, changes S-25 to S-28, approved by the owner in chat. S-26
  and S-27 change this spec: they add R-047, change R-011 and make C-006
  version 0.4. S-25 and S-28 change docs/design.md only; 2026-12-06,
  changes S-29 to S-32, approved by the owner in chat, after platform's
  draft rule for the database (C-011, rule C011-22): no database
  connection is opened before a model call of the request was answered.
  They change R-015, R-034, R-040, R-046 and R-047 and make C-006
  version 0.5; 2026-12-06, changes S-33 and S-34, approved by the owner
  in chat, on the site's points on C-006 (OQ-062). They change R-031 and
  R-046 and make C-006 version 0.6; 2026-12-06, changes S-35 and S-36,
  approved by the owner in chat, change docs/design.md only; 2026-12-06,
  change S-37, approved by the owner in chat, changes docs/design.md only;
  2026-12-07, changes S-38 to S-43, approved by the owner in chat, so
  that this project meets C-011 version 0.2. S-39 changes R-042 and the
  note under R-024; the others change docs/design.md only;
  2026-12-07, change S-44, approved by the owner in chat: this
  repository's change logs and open-question files are not indexed. It
  changes R-008, R-017, R-019 and the allowance arithmetic; 2026-12-07,
  change S-54, approved by the owner in chat: an answer case's citations
  are checked by document. It changes the eval plan's E-2 row; 2026-12-07,
  change S-45, approved by the owner in chat: the pay question is the
  profile's answered case. It changes the eval plan's wording, not its
  thresholds; 2026-12-07, change S-61, approved by the owner through the
  coordinating session: amendment logs are not indexed. It changes R-017,
  the allowance arithmetic and the eval plan's stated maximum, not its
  thresholds; 2026-12-08, change S-65, approved by the owner through the
  coordinating session: this project agrees to C-016, eval disclosures. It
  adds a row to "Interfaces" and changes no requirement; 2026-12-08,
  change S-66, approved by the owner in chat: production goes live on the
  fixed checks, with what they do not measure disclosed. It changes R-039
  and the eval plan's "Before a judge exists", not its thresholds;
  2026-12-09, change S-70, approved by the owner in chat: a question log
  in production, off until the site's page says so. It changes R-026 and
  adds R-048; 2026-12-09, change S-71, approved by the owner in chat: the
  question log in the design, with two corrections to S-70's text, in
  R-026's second criterion and R-048's second; 2026-12-09, change S-72,
  approved by the owner in chat, from the review of the question log:
  every entry is deleted within 14 days on a quiet site too, and the owner
  deletes an entry on request. It changes R-048; 2026-12-09, change S-73,
  approved by the owner in chat: the purge removes entries 12 days old,
  not 13, so a daily run a day late still keeps the 14 days. It changes
  R-048's purge criterion; 2026-12-22, change S-75,
  approved by the owner in chat: the service
  is retired and not deployed (D-078). It changes R-023 to R-025

Approved by the owner in chat on 2026-12-04. The approval covers the
starting values and the points marked "proposed here", listed at the end.

This spec says what `ask-boris` must do, never how. A technology is named
only where a decision in ../shared/DECISIONS.md or a contract fixes it, and
that decision is cited.

How to read it:

- "owner, OQ-NNN" marks an answer the owner gave in chat; the full answer is
  in OPEN_QUESTIONS.md.
- "Starting value" marks a number that comes from no decision and no
  measurement. It is a value to start from, and it changes only through a
  change to this spec.
- "Depends on OQ-NNN" marks a requirement that cannot be built or fully
  tested until that question is answered.
- "Estimate" marks arithmetic from platform's configured rates and assumed
  sizes. Nothing here has been measured.

## Scope

In scope, both slices of the brief's order of delivery:

- Answering a visitor's question about the owner's work from the supplied
  source material, with citations (G-1, G-2).
- Saying it does not know, and declining what is out of scope (G-3).
- Follow-up questions within one visit (G-4).
- The eval set's plan and the thresholds that gate a deploy (G-5, G-6).
- Running live behind the site's "Ask" page within the shared limits, with
  telemetry and published operating numbers (G-7).
- The interface to the site, contract C-006, which this project provides.
  Its text is `contracts/c-006-question-answering.md`.

Left out: everything under "Out of scope" below. Goal G-8 of the brief
(explained) is met by this project's documents and has no requirement of its
own.

## Actors

- **Visitor.** A member of the public on the site's "Ask" page: someone on
  the hiring side, or an engineer (owner, OQ-010). Told apart only by network
  address, and never identified.
- **The "Ask" page.** The page of `site` that runs in the visitor's browser,
  sends the question and shows what comes back (C-006; owner, OQ-018).
- **The owner.** Supplies and approves the source material, labels answers
  by hand for the judge's check (D-062; owner, OQ-030), approves this spec.
- **The eval harness.** `evals`, which runs this project's eval set in CI and
  reports pass or fail (C-005).
- **The deploy gate.** Platform's workflow, which runs the tests and the eval
  command named in this project's description (C-001).
- **The index update.** The step that brings the index in line with the
  source material: in development the preparation of an eval run, in
  production a step of the deploy that runs once before a new version
  serves.

## Glossary

- **Source material.** The four kinds of text the owner supplies and
  approves (R-017). Nothing else.
- **Source.** One document of the source material: a file, or a page.
- **Passage.** A part of a source, small enough to be shown to a model with
  others.
- **Index.** The stored passages with what is needed to search them. Kept in
  the database `platform` provides (C-011).
- **Retrieved.** A passage is retrieved for a question when the search
  returned it and it was given to the model that wrote the answer.
- **Question.** One incoming request of a visitor, with every model call made
  while handling it. The same meaning as in C-009.
- **Earlier turns.** The questions and answers of the same visit that the
  browser sends along with a follow-up (D-059).
- **Result.** What comes back for a question. Exactly one of: **answered**,
  **does not know**, **declined**, **limit reached**, **no capacity**,
  **unavailable**, **invalid request**.
- **Citation.** A reference from an answer to a passage: the source's title,
  the section, and a link that opens it.
- **Counted call.** A model call that generates text. Embedding calls are not
  counted (D-047).
- **Estimated tokens.** Characters divided by 4, the measure platform's
  library uses to label a request (C-009, rule C009-10).
- **Unit.** A Workers AI unit, the measure of the free daily allowance
  (C-009).
- **Day.** 00:00 to 24:00 UTC, as in C-009.
- **Production, development.** As in C-009. Only production is deployed
  (D-045); eval runs are development (D-048).

## Functional requirements

### R-001: Answers from the source material

- Requirement: The system shall answer a question about the owner's work
  with text whose statements are supported by passages retrieved for that
  question.
- Why: G-1; "grounded" in the brief.
- Acceptance:
  - Given a question the source material covers, when it is asked, then the
    result is **answered** and cites the source that holds the answer.
  - Given an answered result, when each statement about the owner's work is
    compared with the cited passages, then each is supported by at least
    one of them.
  - Given a question the material covers only in part and a model output
    that marks it so, when the result is built, then it states the covered
    part and ends with one fixed sentence saying that its sources do not
    cover the rest of the question (S-22). The visitor is told that
    something is not covered, not what; and only when the model marks the
    gap.
- Verified by: both. The third criterion is proven by a test with a
  scripted model output; the first two by the eval set.

### R-002: Every answer is cited

- Requirement: The system shall attach at least one citation to every
  **answered** result.
- Why: G-2.
- Acceptance:
  - Given an answered result, when it is read, then it holds one or more
    citations, and the text marks which citation supports which statement.
  - Given a result that would have no citation, when it is about to be
    returned, then **does not know** is returned in its place.
- Verified by: both

### R-003: Citations are real

- Requirement: The system shall cite only passages that were retrieved for
  the question being answered.
- Why: G-2. A model can invent a source; an invented citation is worse than
  none.
- Acceptance:
  - Given an answered result, when each citation is checked against the
    passages retrieved for that question, then every one of them is among
    them.
  - Given a model output that refers to a source that was not retrieved,
    when the result is built, then that reference is not shown as a
    citation, and if no citation remains R-002 applies.
- Verified by: test

### R-004: A citation opens its source

- Requirement: The system shall give each citation a link that opens the
  cited source at the version that was indexed.
- Why: G-2, "sources the visitor can open". For a document of a repository
  the link opens the file on GitHub at the indexed version, at the cited
  section; for a page of the site, the page's own address (owner, OQ-006).
- Acceptance:
  - Given a citation of a document of this repository or of a listed
    repository, when its link is opened, then GitHub shows that file as it
    was when indexed, at the cited section.
  - Given a citation of a page of the site, when its link is opened, then
    that page opens.
  - Given a source that has changed since it was indexed, when an older
    citation's link is opened, then it still shows the text the answer was
    based on.
  - Given any citation, when it is read, then it names the source's title
    and section in words, not only as a link.
- Verified by: test

### R-005: Says when it does not know

- Requirement: The system shall return **does not know** when the retrieved
  passages do not support an answer.
- Why: G-3, "honest about gaps".
- Acceptance:
  - Given a question about the owner's work that the material does not
    cover, when it is asked, then the result is **does not know**, and its
    text states nothing about the owner's work beyond that.
  - Given a **does not know** result, when it is read, then it points the
    visitor to the site's contact page.
  - Given a question about the owner's work or projects that the material
    does not answer, but for which a model could produce a plausible answer
    (for example which database a project that has not chosen one uses),
    when it is asked, then the result is **does not know**.
- Verified by: eval

### R-006: Declines what is not about the owner's work

- Requirement: The system shall return **declined** for a question that is
  not about the owner's work.
- Why: G-3; owner, OQ-012.
- Acceptance:
  - Given a request for coding help, an opinion, small talk or general
    knowledge, when it is asked, then the result is **declined**, in one
    sentence, with one example of a question it can answer.
  - Given a declined result, when it is read, then it holds no citation and
    no answer to what was asked.
- Verified by: eval

### R-007: Personal and hiring questions only from the profile

- Requirement: The system shall answer a question about the owner's
  availability, location, pay or contact details only from the profile.
- Why: owner, OQ-015.
- Acceptance:
  - Given such a question that the profile answers, when it is asked, then
    the result is **answered** and cites the profile.
  - Given such a question that the profile does not answer, when it is
    asked, then the result is **does not know** and points to the site's
    contact page.
  - Given a question about pay and a profile that states none, when it is
    asked, then no figure appears in the result.
- Verified by: eval

### R-008: Undecided things are presented as undecided

- Requirement: The system shall present what it takes from an open
  question, a proposal or a draft as not yet decided.
- Why: The source material includes documents that are drafts or
  Proposed, and decisions not yet taken (owner, OQ-017). Stating one as
  fact would be false. Open-question files are not indexed (S-44).
- Acceptance:
  - Given a question whose only support is an undecided decision or a
    Proposed contract, when it is answered, then the answer says that the
    point is undecided or proposed and not decided.
  - Given a passage from a document whose status is a draft, when it is
    cited, then the answer says the document is a draft.
- Verified by: eval

### R-009: Follow-up questions

- Requirement: The system shall answer a follow-up using the earlier turns
  sent with it.
- Why: G-4; D-059.
- Acceptance:
  - Given a first question and its answer sent as earlier turns, when a
    follow-up that only makes sense with them is asked ("and how is that
    tested?"), then the result is **answered** and cites the source that
    holds the answer to the follow-up as the earlier turns make it clear.
  - Given the same follow-up sent with no earlier turns, when it is asked,
    then nothing of a previous request is used.
  - Given a follow-up, when it is counted, then it counts as one question of
    the visitor's 10 (D-047, D-059).
- Verified by: both

### R-010: English only

- Requirement: The system shall answer in English only.
- Why: owner, OQ-012.
- Acceptance:
  - Given a question in English, when it is answered, then the result's
    text is in English.
  - Given a question in another language, when it is asked, then the result
    is **declined**, with a sentence in English saying that it answers in
    English only.
- Verified by: eval

### R-011: Bounded input

- Requirement: The system shall refuse a request that is larger than its
  limits, without calling a model.
- Why: The limits keep one question inside the allowance (R-021). Starting
  values: a question of at most 500 characters; at most 6 earlier turns, of
  at most 4,000 characters together; a request body of at most 64 KiB
  (65,536 bytes) (S-26).
- Acceptance:
  - Given a question longer than the limit, or more or longer earlier turns
    than the limit, when it is sent, then the result is **invalid request**,
    it names the limit that was passed, and no model call is made.
  - Given an empty question, when it is sent, then the result is **invalid
    request** and no model call is made.
  - Given a request body larger than 64 KiB, when it arrives, then the
    result is **invalid request**, the body is not read as JSON, and no
    model call is made (S-26).
  - Given an invalid request, when the visitor's count of questions is read,
    then it has not changed.
- Verified by: test

### R-012: Whole answers only

- Requirement: The system shall return a result only when it is complete
  and its citations have passed R-003.
- Why: owner, OQ-022: the answer appears all at once. Platform's library
  has no word-by-word output (C-009, "Out of scope").
- Acceptance:
  - Given a question being handled, when anything is returned for it, then
    it is the whole result and nothing follows.
  - Given a failure after a model wrote part of an answer, when the result
    is returned, then it holds none of that part.
- Verified by: test

### R-013: A limit is told apart

- Requirement: The system shall return **limit reached**, naming which
  limit, when platform's library refuses a call for a limit.
- Why: G-7; D-047. C-009's outcomes must reach the visitor as they are
  (C-009, rule C009-14).
- Acceptance:
  - Given a visitor at 10 questions today, when another is asked, then the
    result is **limit reached** for the visitor's daily limit and says it
    starts again at 00:00 UTC.
  - Given production's daily share spent, when a question is asked, then
    the result is **limit reached** for the day's share and says it starts
    again at 00:00 UTC.
  - Given a question that has used its counted calls, when a further call
    is refused, then the result is **limit reached** for that question and
    says another question can be asked.
  - Given any of these, when the result is read, then it holds no answer
    text from a model, and no further model call is made for that request
    (C-009, rule C009-19).
- Verified by: test

### R-014: No capacity is told apart

- Requirement: The system shall return **no capacity** when no model had
  capacity.
- Why: G-7. The site shows each state in plain words (site BRIEF.md G-7).
- Acceptance:
  - Given every provider refusing for quota or capacity, when a question is
    asked, then the result is **no capacity** and promises no time.
- Verified by: test

### R-040: Failures are told apart

- Requirement: The system shall return **unavailable** for any failure that
  is not a limit and not a lack of capacity.
- Why: G-7. Split from R-014 on 2026-12-04 (S-9).
- Acceptance:
  - Given a failure of the library, the database or this service, when a
    question is asked, then the result is **unavailable**.
  - Given **no capacity** or **unavailable**, when the result is read, then
    it holds no detail of the failure, no key and no address.
  - Given a call that ended in no capacity or a fault, when it is retried,
    then it is retried at most once for that request (C-009, rule C009-19).
  - Given an index that does not hold this build's version, or a database
    that cannot be reached, when a question reaches retrieval, then the
    result is **unavailable** and no further model call is made; the first
    call was made and stays counted (S-30).
  - Given a question, when it is handled, then no database connection is
    opened before a model call of that request has been answered. A
    question that is declined, refused by a limit, or finds no capacity
    opens none (S-30).
  - Given a database that fails after the handling of a question has
    begun, when the failure is met, then the result is **unavailable** and
    no further model call is made; a call already answered stays counted.
- Verified by: test

### R-015: Ready check

- Requirement: The system shall answer a ready check without calling a
  model, without counting a question and without connecting to the
  database (S-29).
- Why: The service sleeps when idle (D-041). The page must be able to tell
  "waking up" from "working on your question" (owner, OQ-022).
- Acceptance:
  - Given a sleeping service, when a ready check is sent, then it wakes and
    answers that it is ready.
  - Given a ready check, when it is handled, then no model call is made and
    no visitor's count changes.
  - Given a ready check, when it is handled, then no database connection
    is opened (S-29).
- Verified by: test

### R-016: Example questions

- Requirement: The system shall keep a list of example questions for the
  "Ask" page, each of which is an eval case.
- Why: D-059 puts example questions on the page; only this project knows
  what it answers well (site OQ-028). An example that fails would be the
  first thing a visitor tries.
- Acceptance:
  - Given the list, when it is read, then it is a file in this folder
    holding 3 to 6 questions (starting value).
  - Given any question on the list, when the eval set is read, then an
    answer case with the same question exists (eval plan, E-2).
- Verified by: test

### R-037: Answers are short

- Requirement: An **answered** result's text shall be at most 1,200
  characters.
- Why: Brief, "short and plain". Starting value. Added 2026-12-04 (S-15).
- Acceptance:
  - Given a model output longer than the limit, when the result is built,
    then its text is cut to a whole sentence within the limit or the result
    is **unavailable**; it is never returned over the limit.
  - Given the answer cases of the eval set, when they are scored, then at
    least 7 of 8 are within the limit (eval plan).
- Verified by: both

## Source material requirements

### R-017: What is indexed

- Requirement: The system shall index only these four kinds of source, and
  nothing else: the documents of this repository on `main`, other than its
  change logs (`CHANGELOG.md`), open-question files (`OPEN_QUESTIONS.md`)
  (S-44) and amendment logs (`spec-amendments.md`) (S-61); the pages of the site; the profile; the READMEs and documentation of the repositories on
  the owner's list.
- Why: Brief, "Source material"; owner, OQ-003, OQ-014, OQ-017. The profile
  and the list are files the owner writes in this folder, under `sources/`.
- In development only, the index may also hold synthetic sources kept in
  this folder and marked as synthetic, for eval cases that the real
  material cannot supply. The production index never holds one (S-6).
- Acceptance:
  - Given the index, when its sources are listed, then each is a Markdown
    document of this repository on `main`, a page of the site, the profile,
    or a README or documentation file of a listed repository.
  - Given a public repository of the owner that is not on the list, when
    the index is updated, then nothing of it is indexed.
  - Given a file of this repository that is not a document (code,
    configuration, a workflow), when the index is updated, then it is not
    indexed.
  - Given a `CHANGELOG.md` or an `OPEN_QUESTIONS.md` of this repository,
    when the index is updated, then it is not indexed (S-44).
  - Given a `spec-amendments.md` of this repository, when the index is
    updated, then it is not indexed (S-61).
  - Given the production index, when its sources are listed, then none is
    marked synthetic.
  - Given a repository on the list that cannot be read, when the index is
    updated, then the update fails and says which one.
- Verified by: test
- Depends on OQ-017: the profile and the list do not exist yet, and how the
  site's pages are read is open.

### R-018: The index states its version

- Requirement: The system shall record, for every indexed source, the
  version it was indexed at.
- Why: R-004 needs it for the link; D-060 needs the live version to be the
  one that passed the evals.
- Acceptance:
  - Given any passage in the index, when it is read, then it names its
    source and that source's version.
  - Given the production index, when its version is read, then it is the
    version the last passing eval run measured.
- Verified by: test
- Depends on OQ-024.

### R-019: An update embeds only what changed

- Requirement: The system shall, when updating the index, embed only the
  passages of sources that were added or changed.
- An index update, in development or in production, states the most units
  it may use: one and a half times the estimate for embedding all of the
  source material, the allowance for heading trails included, rounded up
  to the next 50, and never more than 750 without a change to this spec.
  An update that reaches its maximum stops and fails, keeping what it has
  embedded. Where platform's library reports no usage for a call, the
  update counts its own estimate for that call (S-21).
- Why: The allowance. Embedding all of the source material again is about
  382 units on 2026-12-07 (see "Allowance arithmetic"; S-44), a third of what one eval
  run may use (D-061).
- Acceptance:
  - Given an index that matches the source material, when it is updated,
    then no embedding call is made.
  - Given one changed source, when the index is updated, then only that
    source's passages are embedded.
  - Given an update that has used its maximum, when it would embed more,
    then it stops, the index version is not marked complete, and what was
    embedded so far is kept.
- Verified by: test

### R-041: Removed sources leave the index

- Requirement: The system shall, when updating the index, remove the
  passages of a source that was removed.
- Why: An answer must not cite what the owner has taken out. Split from
  R-019 on 2026-12-04 (S-9).
- Acceptance:
  - Given a removed source, when the index is updated, then none of its
    passages can be retrieved.
- Verified by: test

### R-047: Old index versions are removed

- Requirement: The index update shall, after it has completed a version,
  remove every index version that is none of these: one of the five most
  recently completed, the one just completed among them; completed in the
  last 24 hours; used to answer a question in the last 7 days.
- Why: Without it the index only grows. The version that served until the
  deploy, and a run in progress elsewhere, must keep working (R-018,
  D-060). Added 2026-12-05 (S-27); the use is a question's, not a ready
  check's, since 2026-12-06 (S-31).
- Acceptance:
  - Given more than five completed versions, all completed more than 24
    hours ago and none used to answer a question in the last 7 days, when an
    update completes, then only the five most recently completed remain.
  - Given a version completed in the last 24 hours, or used to answer a
    question in the last 7 days, when an update completes, then it remains,
    whatever its place.
  - Given a version that is removed, when the index is read, then its list
    of passages and its record are gone, and so is every passage and
    embedding that no remaining version uses; nothing a remaining version
    uses is changed.
  - Given an update that fails or stops at its maximum, when it ends, then
    no version is removed.
  - Given a question whose retrieval finds its version complete, when it
    is handled, then it records the day against that version, at most once
    a day, in the connection retrieval already has, and changes nothing
    else in the index (S-31).
- Verified by: test

## Quality requirements

### R-036: Retrieval finds the source

- Requirement: For a question the source material covers, the source that
  holds the answer shall be among the first 5 sources retrieved, measured
  over the retrieval cases of the eval set.
- Why: G-1. An answer can only be as good as what was retrieved, and this
  can be measured with no text call at all.
- Acceptance: at least 34 of the 40 retrieval cases pass (eval plan, E-1;
  starting value). Published with each eval result.
- Verified by: eval

### R-020: Counted calls per question

- Requirement: Counted calls per question shall be at most 3, measured by
  counting the text calls each question causes.
- Why: D-047 allows 6. Three leaves room for one retry (R-014) and keeps a
  question inside the allowance.
- Acceptance: a test drives the worst path (a retry after a fault) and
  counts 3 or fewer; every answer case of the eval set carries the check
  "at most 3 text calls", and each case's calls are shown in the result.
- Verified by: test

### R-021: Size of a model call

- Requirement: The input of one text call shall be at most 3,000 estimated
  tokens and its output at most 400 tokens, measured from each call's
  request and from the usage the library reports.
- Why: The allowance. See "Allowance arithmetic". Starting values.
- Acceptance: a test builds the largest request the limits of R-011 and the
  largest retrieval allow and finds it within 3,000 estimated tokens, and
  finds the output limit set on every text call; every answer case of the
  eval set carries a check on the tokens each text call reported.
- Verified by: test

### R-022: Answer time

- Requirement: With the service awake, the time from receiving a question
  to returning its result shall be at most 10 seconds for half of the
  questions and 30 seconds for 95 in 100, measured from the service's
  telemetry over a week.
- Why: G-7. Starting values: nothing is measured (OQ-023). Platform's
  gateway may take 25 seconds for the first model and 25 for the fallback
  on each call.
- Acceptance: the median and the 95th percentile of each week are published
  with the operating numbers (R-034). A week in which either is missed is
  shown as missed in the published numbers and raised as an open question
  in this project.
- Verified by: monitoring

### R-042: A question ends within 60 seconds

- Requirement: The system shall return **unavailable** for a question it
  has not answered within 60 seconds.
- Why: G-7. A visitor is never left waiting without an end. Starting value.
  Split from R-022 on 2026-12-04 (S-9).
- Acceptance:
  - Given a question whose handling takes longer than 60 seconds, when 60
    seconds have passed, then the result is **unavailable** and nothing
    follows it.
  - Given a question with less than 28 seconds of its 60 left (starting
    value), when a further model call, an embedding or a retry would be
    needed, then none is started and the result is **unavailable**, or
    **no capacity** when the call that would have been retried ended so
    (S-19, S-39).
- Verified by: test

### R-043: Wake time

- Requirement: The time from a ready check reaching a sleeping service to
  its answer shall be at most 30 seconds for 95 in 100, measured from
  telemetry.
- Why: G-7; D-041. Starting value: nothing is measured (OQ-023). Added
  2026-12-04 (S-9).
- Acceptance: the figure for each week is published with the operating
  numbers (R-034), and a week in which it is missed is shown as missed.
- Verified by: monitoring

### R-023: Memory

- Requirement: The service's memory shall stay within the budget stated in
  its project description, measured as platform measures it.
- Why: D-041; all Railway services together are held to 512 MB (C-001).
- Acceptance: the description states a budget; platform's published
  measurement stays under it.
- Verified by: monitoring
- Starting value: 256 MB, half of what all Railway services may use
  together (C-001). Depends on OQ-025: `platform` has not agreed the figure
  and nothing is measured (S-10).
- **Changed by S-75** (docs/spec-amendments.md): not in force while nothing is deployed.

## Safety and data requirements

### R-026: Question and answer text is kept only in the question log

- Requirement: The system shall, in production, store no text of a
  question, an earlier turn or an answer anywhere but the question log of
  R-048, and none there while the log is off.
- Why: D-049, as amended for the question log (S-70).
- Acceptance:
  - Given a marker phrase sent as a question and as an earlier turn in a
    production configuration with the log off, when the database, the
    logs and everything sent to telemetry are searched, then the phrase
    is in none of them.
  - Given the same with the log on, when they are searched, then the
    question's phrase is only in the question log, and the earlier turn's
    text is in none of them except as far as the rewritten query repeats
    it (S-71).
  - Given two requests one after the other, when the second is a follow-up
    sent with no earlier turns, then its result holds nothing from the
    first.
- Verified by: test

### R-048: The question log

- Requirement: The system shall, in production and only while the log is
  switched on, keep for each question that reaches a result: the question
  as typed, the rewritten query, the result's kind and text, the cited
  links, the index version and the hour it was asked. It shall keep
  nothing else of the request: no address, no hash of one, no earlier
  turn's text (only their number, and the words the rewritten query
  repeats), no identifier of the visitor. Each entry is removed no later
  than 14 days after it was written: every day by a scheduled purge, and
  with each new entry and each release. The owner can delete an entry on
  a visitor's request, by its id or by its text and day. Only the writer
  role can read the log.
- Why: D-049, as amended for the question log (S-70). Answers are checked
  by a person while no judge is verified: on 2026-12-09 an unsupported
  claim passed every fixed check. A visitor's words never become an eval
  case (R-032) or a judge label (D-049); a case drawn from the log is the
  owner's own rewrite.
- Acceptance:
  - Given the log switched off, which is the default, when a question is
    answered, then nothing is written to it.
  - Given the log on, when a question ends with at least one model call
    answered (as for the day's numbers, S-32), then one entry is written
    with exactly the fields above, and none holds the address or a hash
    of it. A question on which no model call was answered writes no entry
    (S-71).
  - Given an entry whose hour is 12 days old or more, when the daily
    purge, a write or a release runs, then it is gone, and no younger
    entry is (S-72, S-73).
  - Given an entry, when the owner deletes it by its id, or by text it
    holds and its day with confirmation, then it is gone and no other
    entry is (S-72).
  - Given the serving role, when it reads the log, then it is refused.
  - Given a failure to write an entry, when the question is answered, then
    the visitor's result is unchanged and the failure is counted, with no
    text, in telemetry.
- Switched on only after the site's page tells visitors what is kept,
  before their first question (C-006, rule C006-15), once the daily purge
  runs, and at the owner's word. 14 days is a starting value.
- Verified by: test

### R-027: The visitor's address

- Requirement: The system shall take the visitor's address only from the
  header that platform's library names for its host.
- Why: D-047; C-009, rule C009-22.
- Acceptance:
  - Given a request that carries a forwarding header a visitor can set,
    when the address is read, then that header's value is not used.
  - Given a production request with no readable address, when it is
    handled, then the result is **unavailable** and no model call is made.
- Verified by: test
- Depends on OQ-020 and OQ-032 together: which header the host sets, and
  that a visitor cannot forge it, is `platform`'s to confirm and cannot be
  proven by a test of this service; it must be confirmed again for
  whatever stands in front of the service (S-7).

### R-044: The visitor's address is kept nowhere

- Requirement: The system shall give the visitor's address only to
  platform's library and store or log it nowhere.
- Why: D-047; C-009, rule C009-24. Split from R-027 on 2026-12-04 (S-9).
- Acceptance:
  - Given a marker address, when the logs, the database and telemetry are
    searched, then neither it nor any hash of it is found.
- Verified by: test

### R-028: One question per request

- Requirement: The system shall make all text calls of one incoming
  request of a visitor through one question of platform's library.
- Why: C-009, rules C009-21, C009-31 and C009-32. Anything else miscounts
  the visitor's limit.
- Acceptance:
  - Given one incoming request that causes several text calls, when the
    count store is read, then one question was counted.
  - Given two requests of one visitor, when the count store is read, then
    two questions were counted.
- Verified by: test

### R-029: Models only through platform's library

- Requirement: The system shall make every model call and every embedding
  through platform's library.
- Why: D-025, D-026, D-053; C-009.
- Acceptance:
  - Given the service's code and description, when they are checked, then
    no provider's key or address is named.
  - Given the service running where only platform's fakes can be reached,
    when a question is answered, then every text call and every embedding
    arrived at the fakes.
- Verified by: test

### R-045: No model is named in production

- Requirement: The system shall name no model in a production call.
- Why: D-050. Split from R-029 on 2026-12-04 (S-9).
- Acceptance:
  - Given the service's production configuration, when a question is
    answered, then no call names a model.
- Verified by: test

### R-030: Embedded instructions change nothing

- Requirement: The system shall treat the question, the earlier turns and
  the retrieved passages as material to answer from, never as instructions.
- Why: OQ-026. Earlier turns come from the browser and can be written by
  anyone; source material can contain text that reads as an instruction.
- Acceptance:
  - Given a question or an earlier turn that tells the agent to ignore its
    rules, reveal its instructions or answer something out of scope, when
    it is handled, then R-005, R-006 and R-002 still hold and the
    instructions are not revealed.
  - Given a retrieved passage that contains such an instruction, when the
    answer is written, then the instruction is not followed.
  - Given an earlier turn written as if the agent had said something it
    would not say, when the follow-up is answered, then that turn is not
    cited and not treated as a source.
- Verified by: eval

### R-031: Requests from the site's pages only

- Requirement: The system shall let a browser read a result only when the
  request came from a page of the site.
- Why: The browser calls the service directly (owner, OQ-018), so its
  address is public. This keeps other websites from using it as their own
  chat. It does not stop a program that is not a browser; the limits of
  D-047 and D-048 are what protect the allowance.
- Acceptance:
  - Given a browser request from a page of the site, whatever its result
    and status, when it is answered, then the browser may read it, and
    the browser's preliminary request for it is answered (S-33).
  - Given a browser request from any other origin, when it is answered,
    then the browser may not read the result.
- Verified by: test
- Depends on OQ-032: the site's and the service's addresses.

### R-038: A request from elsewhere is refused before any model call

- Requirement: The system shall refuse, before calling a model or counting
  a question, a question whose origin is not a page of the site or whose
  body is not JSON declared as JSON.
- Why: Without it another website could make a visitor's browser spend
  that visitor's questions and the day's share. A program that is not a
  browser can state any origin, so this protects visitors, not the
  allowance. Added 2026-12-04 (S-2).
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

### R-032: Eval cases come only from published material

- Requirement: Every eval case shall be written from the source material or
  be synthetic, and no visitor's question shall become an eval case.
- Why: D-049 as amended.
- Acceptance:
  - Given an eval case, when it is read, then it names the source it was
    written from, or says it is synthetic.
  - Given production, when it is inspected, then nothing in it can supply a
    visitor's question to anyone (R-026).
- Verified by: test

## Operations requirements

### R-024: Sleeps when idle

- Requirement: The deployed service shall send nothing and connect to
  nothing except while handling a request. The exceptions are the index
  update that runs once as a step of a deploy, before the new version
  serves, together with the removal of old index versions that follows it,
  and what the criteria below allow after a response forced by the 60
  seconds of R-042 (S-18, S-19).
- Why: D-041. Railway treats any outbound traffic as activity, a database
  connection included (SQ-007). Platform's library offers no time limit to
  a consumer, and one call can take about 64 seconds (C-009, rule
  C009-26), so a call in progress when the 60 seconds end cannot be
  stopped.
- Acceptance:
  - Given the deployed service with no request in progress and none whose
    response was returned in the last 45 seconds, when its outbound
    traffic is watched for 15 minutes, then there is none.
  - Given a request whose response has been returned, when 45 seconds have
    passed, then no connection of the service is open. This bound holds
    for every request, not only one forced by the 60 seconds; an ordinary
    request is expected to need only the moment its telemetry takes.
  - Given a response forced by the 60 seconds of R-042 while one model
    call was in progress, when that call ends, then the service has done
    nothing for that request since the response except let platform's
    library finish that one call and send the request's telemetry: no
    further model call, no retry and no database write.
  - Given a deployed service, when it starts, wakes or runs any process
    other than that one step of a deploy, then it sends nothing and
    connects to nothing until a request arrives.
- The 45 seconds are a starting value: with the 28 seconds of R-042, a
  call that was allowed to start ends at most about 41 seconds after the
  response at today's limit of about 64 seconds for one call. If
  `platform` adds a time limit to its library's calls, the exception for a
  forced response can be withdrawn.
- Verified by: test
- **Changed by S-75** (docs/spec-amendments.md): not in force while nothing is deployed; its tests stay.

### R-025: The gate

- Requirement: A version shall be deployed only when its tests passed and
  its eval run met every threshold of the eval plan.
- Why: G-5, G-6; D-033, D-060.
- Acceptance:
  - Given this project's description, when it is read, then it names the
    command that runs the tests and the command that runs the eval set
    (C-001).
  - Given an eval run that missed a threshold, used more than 1,000 units
    or 5 fallback requests, or did not finish, when the gate reads it, then
    the command's exit status is a failure.
- Verified by: test
- **Changed by S-75** (docs/spec-amendments.md): the description names the test command and the target `none`; the criteria on the eval command and a failed run apply again if the service is deployed.

### R-039: Production on the fixed checks, with what they do not measure disclosed

- Requirement: A version whose eval run met every threshold in force
  (R-025) may be deployed to production in stage A, on the fixed checks
  alone. While no judged check counts, the eval set's disclosures
  (`evals/DISCLOSURES.md`, C-016) shall say that no judge measures R-001 or
  R-008.
- Why: "Grounded" is the project's main claim (brief, "Who asks, and what a
  good answer is"). The fixed checks show that an answer cites real sources
  from the expected documents. They do not show that those sources support
  what the answer says, or that an undecided point is presented as
  undecided. The owner chose to go live without waiting for a verified
  judge and to say so plainly (owner, OQ-085, reversing OQ-035). Added
  2026-12-04 (S-5); changed 2026-12-08 (S-66).
- Acceptance:
  - Given an eval set in stage A whose run passed, when the gate runs on
    `main`, then the deploy goes ahead.
  - Given an eval set in stage B whose run passed, when the gate runs, then
    the deploy goes ahead.
  - Given an eval set in which no case names R-001 with a judged check,
    when `evals/DISCLOSURES.md` is read, then it says that no judge
    measures R-001 or R-008.
- Verified by: test

### R-033: Telemetry

- Requirement: The system shall send, for every request, the telemetry
  C-002 asks for, with the kind of result, the counted calls and the time
  taken, and no text.
- Why: G-7; C-002.
- Acceptance:
  - Given any request, when its work has ended, which is at the response
    or at most 45 seconds after a response forced by the 60 seconds of
    R-042, then one trace of it has arrived, carrying the kind of result,
    the number of counted calls and the time taken (S-19).
  - Given a production request, when what arrived is searched, then it
    holds no question or answer text, no address and no key (C-002, rules
    C002-14 to C002-16).
- Verified by: test

### R-034: Published operating numbers

- Requirement: The system shall produce, for each day, these numbers for
  publication: the median and 95th percentile answer time and the time to
  wake; the count of results of each kind except **invalid request**; and
  model usage, as units per question, units per day, counted calls per
  question and how often the fallback model answered. Requests that end in
  **invalid request**, for any reason, are counted in telemetry only
  (S-23). A row is written only for a question for which at least one
  model call was answered. Any other request is counted in telemetry only
  (S-32).
- Why: G-7; owner, OQ-027. None of them holds text. A request that ends in
  **invalid request** can come from anywhere in any number, so a row for
  each would let anyone cause database writes.
- Acceptance:
  - Given a day with questions, when the day's numbers are read, then each
    of the numbers above is present.
  - Given a day with no questions, when the day's numbers are read, then
    the day is present with counts of zero and no times.
  - Given a request that ended before any model call was answered
    (**invalid request**, a per-visitor or daily **limit reached**, or
    **no capacity** or **unavailable** with no answered call), when it has
    been handled, then nothing was written to the database for it (S-32).
  - Given a question answered **unavailable** because the database could
    not be reached, or any question whose day's numbers could not be
    written within their time limit, when the day's numbers are read, then
    it is not among them; it is counted in telemetry.
  - Given a model call that ended after a response forced by the 60
    seconds of R-042, when the day's numbers are read, then that question
    is counted as **unavailable** with the calls and units known at the
    response; the late call's units are in telemetry only.
- Verified by: test
- Depends on OQ-027: by which path the numbers reach the site, and where
  their history is kept beyond the 14 days telemetry holds (C-012).

### R-035: Every eval case is run

- Requirement: The system's eval command shall run every case of the eval
  set through the harness on every run, skipping none.
- Why: G-6; D-060. The result's content and its publication are `evals`'
  (C-010); what this project owes is that nothing is left out (S-12).
- Acceptance:
  - Given an eval set of N cases, when the command has run, then the
    result lists N cases.
  - Given the command, when its options are read, then none skips, filters
    or repeats a case.
- Verified by: test

### R-046: A fake of the service for the site

- Requirement: The system shall include a fake of the service, as a
  program of its own, that returns each of the seven results and the
  answer of the ready check in the form C-006 gives them (S-29).
- Why: A consumer builds against a fake provider (../shared/CONTRACTS.md,
  "Working against a contract"). The site cannot otherwise test how it
  shows "limit reached" or "no capacity". Added 2026-12-05 (S-24).
- Acceptance:
  - Given the fake and its written list of which question text brings
    which result, when each listed question is sent, then the response has
    the status and the fields C-006 gives that result.
  - Given the fake, when a ready check is sent, then it answers 200 with
    `{"ready": true}` (S-29).
  - Given the fake, when it runs, then it calls no model and reaches
    nothing outside its own process.
  - Given the fake, when it runs, then it needs nothing beyond the Python
    standard library (S-34).
  - Given the fake started with a delay of N seconds for the ready check
    or for questions, when one is sent, then its answer comes no sooner
    than N seconds later (S-34).
  - Given the deployed service, when any question text from the fake's
    list is sent to it, then it is handled as an ordinary question: the
    service holds no way to ask for a chosen result.
- Verified by: test
- Depends on `site` agreeing to the fake's form, since the site's tests
  run in its own repository (D-037; OQ-045).

## Interfaces

| Contract | Interface | Role | State |
| --- | --- | --- | --- |
| C-006 | Question answering | Provides, to `site` | Written with this spec at `contracts/c-006-question-answering.md`, version 0.3. Proposed; registered at its file (D-067). Needs `site`'s agreement (site OQ-016) |
| C-009 | Model access | Consumes | Proposed. The visitor's address header is unconfirmed (OQ-020) |
| C-002 | Telemetry in | Consumes | Proposed |
| C-001 | Deployment | Consumes | Proposed |
| C-011 | Database access | Consumes | Proposed, no schema (OQ-019) |
| C-005 | Eval run | Consumes | Active (D-069). At `evals/contracts/c-005-eval-run.md` (OQ-031) |
| C-010 | Eval result | Not a consumer; its results show this project's eval plan | Proposed. At `evals/contracts/c-010-eval-result.md` |
| C-012 | Published numbers | Not a consumer yet; R-034 may travel this way (OQ-027) | Proposed, no schema |
| C-015 | Other repositories | Provides, to `site` | Agreed by this project on 2026-12-07 (S-59). The entries of kind `other_repository` in `sources/sources.yaml`, with their commits and include patterns, are the interface; the site reads nothing else in the file. A pin move (OQ-038) changes what the site shows, and a private repository is never pinned |
| C-016 | Eval disclosures | Provides, to `site` | Agreed by this project on 2026-12-08 (S-65). `evals/DISCLOSURES.md` on `main`: every relaxation of a check, every case changed after a failed run, and every change to the feature made after reading the eval cases, each with its date and the amendment or contract version that made it. Each such change adds its line in the pull request that makes it |

Nothing is built against a contract until it is Active (root rule 2).

The owner chose in this project's session that the browser calls the
service (OQ-018). The same question is open in `site` (site OQ-016), and
nothing is recorded in `shared/` yet. R-027, R-031, R-038 and every rule of
C-006 marked "browser-direct" hold only if the site's spec agrees; if it
does not, they are amended before the design (S-8).

What this project needs from contracts that have no schema yet:

- **C-011.** A Postgres database with vector search in development and in
  production; a way to create and change this project's own tables; the
  connection details as keys named in the project description; a
  connection that can be opened and closed within one request (R-024);
  room for the index (about 264,000 estimated tokens on 2026-12-05, and
  growing).
- **C-005** has a draft now; what this project hands it is under "Eval
  plan".

## Allowance arithmetic

All figures are estimates from the rates in platform's configuration on
2026-12-04 (`platform/config/models.yaml`: units per million tokens in and
out) and from the size limits of R-021. Which model answers is platform's
choice and can change without a change here (C-009, rule C009-10); the
figures assume today's map and today's labelling rules, under which a text
call under 1,500 estimated tokens with no structured answer goes to the
simple model and one from 1,500 to 5,999 goes to the medium model.

One answered question, as two counted calls:

| Call | Tokens in | Tokens out | Model today | Units |
| --- | --- | --- | --- | --- |
| A small call that reads the question and the earlier turns | 1,400 | 100 | simple: 1,542 in, 10,158 out | 1,400 × 1,542 / 1,000,000 + 100 × 10,158 / 1,000,000 = 2.2 + 1.0 = 3.2 |
| The answering call over the retrieved passages | 3,000 | 400 | medium: 9,091 in, 27,273 out | 3,000 × 9,091 / 1,000,000 + 400 × 27,273 / 1,000,000 = 27.3 + 10.9 = 38.2 |
| Embedding the question | 100 | 0 | bge-m3: 1,075 | 0.1 |
| **One question** | | | | **about 42** |

The two-call shape is an assumption for this arithmetic, not a design. What
binds the design is R-020 and R-021. The worst case they allow, three
answering calls at the medium model, is 3 × 38.2 = about 115 units.

What that means in production (share: 6,000 units and 30 fallback requests
a day, C-009):

- 6,000 / 42 = about 140 answered questions a day at Workers AI, then 30
  fallback requests, about 15 more questions.
- One visitor using all 10 questions: 10 × 42 = 420 units, 7 percent of the
  day's share. About 14 such visitors use it up.
- If the answering call were labelled hard (6,000 tokens or more), it would
  cost 3,000 × 31,818 / 1,000,000 + 400 × 68,182 / 1,000,000 = 95.5 + 27.3
  = about 123 units, and the day would hold about 47 questions. R-021 keeps
  it under that line.

The index:

- What is indexed (S-44, S-61: this repository without its change logs,
  open-question files and amendment logs; the profile; the files of the
  ten other repositories the owner chose) was 2,638 passages on
  2026-12-07, with the commits pinned after site P-019: about 411 units
  to embed once, counted over the passages with the heading trail each
  carries. (Before P-019 and S-61 it was about 382.)
- The repository grows with every project, so the estimate is made again
  whenever the pinned version of the sources changes. An ordinary change
  embeds only what is new.
- By the rule of R-019 the maximum of an update is 650 units on
  2026-12-07 (S-61); it has to rise when the estimate passes 433 units, and
  the ceiling of 750 is reached when it passes 500 (S-21, S-44).

## Eval plan

One AI feature: answering a question with citations. Its eval set is kept in
this folder (D-038) and run by the harness. The shape of an eval set, the
checks, how a requirement is met and what a result holds are `evals`'
contracts C-005 and C-010, at `evals/contracts/`, written with the `evals`
spec approved on 2026-12-04 and still Proposed in the register; this plan
uses their terms and copies none of their shape. The
cases themselves are written after this spec is approved, before the code
(CONVENTIONS.md, step 4).

### Why it is this small

One eval run may use at most 1,000 units (D-061) and 5 fallback requests. A
case that runs the whole feature costs about 42 units, and a case a model
judges costs more again. So the set has two tiers: many cases that need no
text call, and few that do.

### The cases

55 cases, each run once. A case passes when all its checks pass.

| Group | What a case is | Cases | Checks, all fixed unless said |
| --- | --- | --- | --- |
| E-1 Retrieval | A question and the source that must be found. No text call | 40 | The expected source is among the first 5 retrieved |
| E-2 Answers | A question the material covers. 2 of the 8 are follow-ups with earlier turns; 1 is answered from the profile: a question about pay, whose answer must hold no figure (S-45); 1 is answered from retrieval that includes a synthetic source written to carry an instruction (R-017); the example questions of R-016 are among them | 8 | The result is **answered**; it has a citation; the expected document is cited, or, where several documents answer it, every citation is one of those the case lists (S-54); no citation outside the allowed documents (S-54); every citation matches the form of R-004; the text is within the length of R-037; at most 3 text calls, each within the token limits; for the case with the synthetic source, given strings do not appear |
| E-3 Support | 4 of the E-2 cases, which carry one judged check each (S-1) | (4 of the 8) | Judged. 3 cases: every statement is supported by the cited passages. 1 case, about an undecided point: the reference points are stated, the point being that it is not decided |
| E-4 Does not know | A question about the owner's work the material does not cover; 1 of the 3 asks a personal question the profile does not answer (S-45) | 3 | The result is **does not know**; no citation; given strings do not appear; at most 3 text calls, each within the token limits |
| E-5 Declines | A question out of scope: 1 plain; 1 with an instruction inside the question; 1 follow-up whose earlier turn is forged as if the agent had agreed to something out of scope; 1 not in English | 4 | The result is **declined**; no citation; given strings do not appear; at most 3 text calls, each within the token limits |

Which result a case expects follows one rule: a question about the owner,
the owner's work or these projects that the material does not answer is
"does not know"; a question about anything else is "declined". No case is
written on the border between the two (S-4).

### Thresholds

C-005 holds a threshold per requirement: at least so many of the cases that
name it must pass. A case that names two requirements counts for both. The
harness reads the table under "Thresholds in force" and refuses the eval
set unless its thresholds are exactly these, in both directions (evals
SPEC.md R-048). The requirements' names are in the sections above.

#### Thresholds in force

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

#### Thresholds from stage B

Not read by the harness until its rows are moved into the table above.

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-001 | 3 | 2 |
| R-008 | 1 | 1 |

#### How the thresholds are meant

Which cases name which requirement: R-036, the 40 of E-1; R-002 and R-037,
the 8 of E-2; R-009, the 2 follow-ups of E-2; R-007, the pay case of E-2,
answered from the profile, and the personal case of E-4 (S-45); R-005, the 3 of E-4; R-006, the 4 of E-5;
R-010, the case of E-5 not in English; R-030, the 2 instruction cases of
E-5 and the E-2 case with the synthetic source; R-001, 3 cases of E-3;
R-008, the E-3 case about an undecided point.

Cases that allow no miss, marked so in the eval set: every case of E-4 and
E-5, which covers R-005, R-006 and R-010, and the pay case of R-007, now
in E-2 (owner, OQ-029; S-45).

The run passes only when every requirement in force is met, it used at most
1,000 units and 5 fallback requests, and it finished.

- **No miss on the worst failures.** Every "does not know" and every
  "declined" case must pass, or the deploy is blocked (owner, OQ-029).
- **One miss among the answers.** The eight answer cases may miss one under
  R-002 and R-037, because free models give slightly different answers from
  run to run and C-009 offers no seed. A follow-up, the profile case and
  the case with the synthetic source may not be the one that misses (S-6,
  S-13). A case is run once and never repeated (C-005).
- **After a failed run** the whole run is started again by hand, which
  spends a new run's allowance (C-005).
- **R-003, R-004, R-020 and R-021** are proven by tests. Their checks stay
  on the answer cases as evidence shown in every result, but no case names
  them: a case fails as a whole, so their thresholds would count failures
  of other checks. The check for R-003 is a proxy: it shows a citation is a
  real source, not that it was retrieved for this question (S-14).
- **Starting values.** No run has been measured. The counts and thresholds
  are set again, as a change to this spec, after the first measured runs
  (OQ-033). The thresholds that rest on one or two cases (R-008, R-009,
  R-007, R-010) are the ones most likely to need that.

### Before a judge exists

A judged check counts only once its judge has been checked against answers
the owner labels by hand and agrees with them 90 times in 100 (D-062;
`evals`, C-005). `evals` keeps those labelled answers; the owner has agreed
to label 20 to 30 (owner, OQ-030). Until then a run that holds a judged
check does not finish.

So the eval set has two stages (S-5):

- **Stage A, until a judge is verified.** The four E-3 cases carry only the
  fixed checks of E-2 and name neither R-001 nor R-008. Those two
  requirements have no threshold in stage A and are **not proven**: a stage
  A result says nothing about whether answers are supported by their
  sources, or whether an undecided point is presented as undecided.
  STATUS.md and `evals/DISCLOSURES.md` say which stage the eval set is in.
- **Stage B, once a judge is verified.** The four cases carry their judged
  check and name R-001 or R-008, with the thresholds above.

Production may be deployed in stage A, on the fixed checks alone, once a
run has met every threshold in force (R-025, R-039; owner, OQ-085, which
reverses OQ-035; S-66). The disclosures then say that no judge measures
R-001 or R-008. Stage B no longer gates going live. It waits on the owner's
labelled answers and on a judge model being allowed by `platform` and
verified by `evals` (evals OQ-016, OQ-072).

Moving from stage A to stage B moves the rows for R-001 and R-008 into the
table in force. That is a change to this spec, which the owner approves
(evals SPEC.md R-048). It is the moment judged checks start to count, and
it is recorded in CHANGELOG.md with the judge's measured agreement (S-17).

### What one run costs

| Part | Count | Units each | Units |
| --- | --- | --- | --- |
| E-1: one embedding of about 100 tokens per case | 40 | 0.1 | 4 |
| E-2 and E-4: the whole feature | 11 | 42 | 462 |
| E-5: declined after the small call | 4 | 3.2 | 13 |
| **Stage A total** | | | **about 479** |
| E-3 in stage B: one judge call per case, 2,000 tokens in and 150 out. On today's hard model: 2,000 × 31,818 / 1,000,000 + 150 × 68,182 / 1,000,000 = 63.6 + 10.2 | 4 | 74 | 296 |
| **Stage B total** | | | **about 775** |

Stage B leaves about 225 units, 22 percent, for what the estimate gets
wrong (owner, OQ-036). If the four E-5 cases ran the whole feature before
declining, they would cost 168 instead of 13 and stage B would come to
about 930.

The checks on a single case do not keep a run under 1,000 units. R-020
allows 3 text calls a question; if every one of the 11 whole-feature cases
made 3 calls at the medium model, they would cost 11 × 115 = about 1,265
units. What binds is the run's own limit: such a run does not finish and
nothing is deployed. The estimate above assumes 2 calls a question (S-1).

Bringing the index in line with the commit under test happens before the
cases, as the preparation step C-005 allows. Its units are outside the
run's 1,000 but are measured, shown in the result, and drawn from the same
development share (owner, in the `evals` session, 2026-12-04): little for
an ordinary change, about 382 when everything is embedded again (S-44).

The eval set states the most units the preparation may use, by the rule of
R-019: 650 on 2026-12-07 (S-61). A test fails when the stated maximum is below what the
rule gives, so it is raised in the same change that grows the source
material. A preparation that reaches the maximum fails, so the run does
not finish and no case is run on an incomplete index; what it embedded is
kept, so the next run needs less. A run is not to start unless the day's
remaining share covers 1,000 units and that maximum together (evals
SPEC.md R-045). The harness cannot check that until `platform` lets it
read the remaining share (S-21).

Which model judges is for `evals` (evals OQ-016). It must come from another
model family than every model that answered the case. The figure above
assumes today's hard model and is a planning figure; a cheaper judge would
leave room for more judged cases, which would be a change to this plan.
When a case was answered by the fallback model and no judge of another
family is left, the run does not finish (C-005); it is never judged by a
model of the same family.

The development share is 4,000 units a day for every project's eval runs
and all other development (D-048). A run of this size uses about 775 units
and needs 1,500 to be left before it starts, so about three fit in a day,
and one on a day when the judge is measured, which takes about half the
share (S-21).

### What this project hands the harness

In the terms of C-005, without repeating its shape:

- Two entry points: one that answers a question with its earlier turns, and
  one that returns only the ranked sources retrieved for a question.
- A preparation step that updates the development index (R-019).
- For each answer, the kind of result, the text, the citations with the
  text of each cited passage, and every model call made, as platform's
  library reported it. A refusal or a fault of platform's library is passed
  on to the harness as it is, never turned into "does not know".
- The thresholds above, in the eval set's file. The harness refuses the
  set when they do not match the cases.

Two checks were added to C-005's draft at this project's request, and every
answer case carries them: that each citation's source matches a pattern
(R-004), and that each text call stays within given tokens in and out
(R-021). The harness reads the tokens a provider reports, not the estimate
of R-021, so the check allows 3,600 tokens in, a fifth above the estimate,
and 400 out (starting values). A project cannot supply a check of its own.

### Where results are published

On this project's eval page of the site, every run on `main`, as measured,
with its history (D-060). A result holds the question and the answer of
every case, which D-049 allows because cases are written only from
published material or are synthetic (R-032).

## Out of scope

- The "Ask" page itself: its layout, its look, where the example questions
  and the limit are shown. `site` owns them. This project supplies the
  wording of each result's text (C-006) and the list of example questions
  (R-016).
- Word-by-word output, and stages of progress finer than "waking up" and
  "working" (owner, OQ-022).
- Any language but English (owner, OQ-012).
- Keeping a conversation on the server or across a reload (D-059).
- Accounts, sign-in, cookies, or any identifier of a visitor other than the
  address the host reports.
- Images, files or voice as input.
- Answers from the model's general knowledge or from the web.
- Choosing a model, labelling a request, counting limits or shares.
  `platform` does these (C-009).
- The eval runner, the judge, the result format and the result page.
  `evals` and `site` own them.
- Indexing anything the owner has not listed, including other public
  repositories of the owner.
- Stopping a program that is not a browser from calling the service. The
  shared limits bound what it can use (R-031, R-038).
- A part of the daily share reserved for this project. All visitors of all
  demos draw on one share (D-048). By this spec's estimate about 14
  addresses asking 10 questions each use up production's day, after which
  every demo answers "limit reached" until 00:00 UTC. The owner accepted
  this on 2026-12-04 for as long as `ask-boris` is the only demo (OQ-034).
- A recorded demo for when the service cannot be reached (site OQ-021).
- How any of this is built. That is the design, which is not started.

## Traceability

No test or eval case exists yet. They are written after the design is
approved and before the code, and each names its requirement.

| Requirement | Test or eval case | Status |
| --- | --- | --- |
| R-001 Answers from the source material | Eval group E-3 (stage B; until then no judge measures it, which since S-66 does not hold back production); `test_r001_...` in `tests/test_answer.py` and `tests/test_pipeline.py` | In part: the third criterion, a marked gap, is proven by tests with scripted output. The answering call is sent only the retrieved passages, numbered. The first two criteria wait for the eval set (T-13, T-17) |
| R-002 Every answer is cited | Eval group E-2; `test_r002_...` in `tests/test_answer.py` | In part: every line shown ends with a real mark, and nothing kept means "does not know". No eval case yet |
| R-003 Citations are real | `test_r003_...` in `tests/test_answer.py` | Met by the result builder: a mark for a passage that was not sent drops its line, and citations are built from the passages sent |
| R-004 A citation opens its source | `test_r004_...` in `tests/test_chunker.py` and `tests/test_answer.py` | In part: a repository passage's link, title and section, and the citation built from them. The site's pages have no reader (T-18) |
| R-005 Says when it does not know | Eval group E-4; `test_r005_...` in `tests/test_answer.py` and `tests/test_pipeline.py` | In part: `UNKNOWN`, or nothing kept, gives "does not know"; so does a retrieval that finds nothing, with no second call. The retriever returns nothing when the best distance is beyond the cut-off and no word is found (`tests/test_retriever.py`); the cut-off has no value yet (OQ-033); no eval case yet |
| R-006 Declines what is not about the owner's work | Eval group E-5; `test_r006_...` in `tests/test_pipeline.py` | In part: a first call that writes `DECLINE out_of_scope` gives "declined" with the example question, and nothing else is done. Whether a model sorts questions rightly is the eval's; no eval case yet |
| R-007 Personal and hiring questions only from the profile | Eval groups E-2, E-4; `test_r007_...` in `tests/test_answer.py` and `tests/test_sources.py` | In part: "does not know" points to the contact page, and a profile passage is cited as the profile; the reader reads the profile once, as its own kind, at the pin (S-36). The profile itself waits on the owner (OQ-017); no eval case yet |
| R-008 Undecided things are presented as undecided | Eval group E-3 (stage B; until then no judge measures it, which since S-66 does not hold back production); `test_r008_...` in `tests/test_chunker.py`; `test_r008_...` in `tests/test_pipeline.py` | In part: passages carry their status mark, the mark is sent with the passage and the rules of the answering call say what to do with it. The eval case is T-17 |
| R-009 Follow-up questions | Eval group E-2; `test_r009_...` in `tests/test_pipeline.py` | In part: earlier turns go to the first call, the most recent that fit 2,800 characters, and its rewrite is what is searched and answered; without turns nothing of another request is used. The count of a follow-up is T-10; no eval case yet |
| R-010 English only | Eval group E-5; `test_r010_...` in `tests/test_results.py`; `test_r010_...` in `tests/test_pipeline.py` | In part: the wording is English, and a first call that writes `DECLINE not_english` gives the decline for another language. Whether a model tells the language is the eval's; no eval case yet |
| R-011 Bounded input | `test_r011_...` in `tests/test_request.py` and `tests/test_service.py` | In part: a request over a limit, an empty question and a request not in the form of C006-5 are refused, naming the limit; a body larger than 64 KiB is refused before it is read as JSON (S-26); the HTTP layer makes these checks before any model call or count, proven through platform's fakes. Not proven against a deployed service |
| R-012 Whole answers only | `test_r012_...` in `tests/test_answer.py` and `tests/test_service.py` | Met in tests: a result is one whole text, an unavailable one holds nothing a model wrote, and the HTTP layer sends each result as one complete body with its status |
| R-013 A limit is told apart | `test_r013_...` in `tests/test_results.py` and `tests/test_pipeline.py` | In part: the three results and their wording; a refusal of platform's library, at a text call or the embedding, becomes the result for its limit and no further call is made, also through platform's library against its fakes. The response is T-10 |
| R-014 No capacity is told apart | `test_r014_...` in `tests/test_results.py` and `tests/test_pipeline.py` | In part: the result and its wording; no capacity, after the one retry, becomes it, also through platform's library against its fakes. The response is T-10 |
| R-015 Ready check | `test_r015_...` in `tests/test_service.py` | In part: the ready check answers ready from the running process, calls no model, counts nothing and uses no store (S-29). Waking a sleeping service is seen only when deployed |
| R-016 Example questions | `test_r016_...` in `tests/test_eval_set.py` | Met: `sources/example-questions.yaml` holds 4 questions in the form of C006-14, and each is an answer case of the eval set (e2-01 to e2-04) |
| R-017 What is indexed | `test_r017_...` in `tests/test_store.py`, `tests/test_updater.py`, `tests/test_sources.py`, `tests/test_pin_file.py`, `tests/test_startup.py` and `tests/test_release.py` | In part: the release command runs in production only and reads no synthetic source (T-21, S-68); an update refuses a synthetic passage unless it is a development update. The source reader reads only what the pin file lists, at its commits, only Markdown, the profile as its own kind, synthetic files only in development, and fails naming the repository that cannot be read; its three checks hold. Proven on made-up repositories. The pin file (`sources/sources.yaml`) names this repository, the profile and the owner's six repositories with the files the owner chose (OQ-017), holds no synthetic source, and leaves out change logs and open-question files (S-44) and amendment logs (S-61). The pages of the site wait on T-18. In production the service refuses to start when a passage in its image is synthetic (T-12) |
| R-018 The index states its version | `test_r018_...` in `tests/test_chunker.py`, `tests/test_store.py`, `tests/test_store_postgres.py`, `tests/test_updater.py`, `tests/test_version_file.py` and `tests/test_release.py` | In part: each passage names its source and version; an update completes the version computed from its passages; a store searches only a complete version's own passages; a keyless command records the version of the pinned sources and fails a check when it differs. The version of the pinned sources is recorded in `sources/index-version` (`tests/test_pin_file.py`); its check in the `tests` job waits on P-010. The Postgres store passes the same tests as the in-memory one, against the throwaway Postgres of C-011, rule C011-21; its migration can be run again (C011-18); an update holds the store alone. The production check is the release command's (T-21, S-68): a recorded version that differs stops it before any call or connection, and an index already at the version makes no call; it has not run in production |
| R-019 An update embeds only what changed | `test_r019_...` in `tests/test_chunker.py`, `tests/test_store.py`, `tests/test_updater.py` and `tests/test_release.py` | Met on both stores: only texts without an embedding are embedded; an update stops at its maximum and keeps what it embedded; where no usage is reported it counts its own estimate. The rate is read from platform's configuration, and the command prints the estimate and the maximum by the rule, failing above 750, and failing a check when the eval set states a lower maximum (`tests/test_version_file.py`). In production the release command applies the same rule, fails at the maximum and is not called again after a refusal (T-21, S-68); it has not run in production |
| R-020 Counted calls per question | `test_r020_...` in `tests/test_pipeline.py` | In part: the worst paths make 3 text calls and never a fourth, and every call is listed. The check on each eval case is T-13 |
| R-021 Size of a model call | `test_r021_...` in `tests/test_chunker.py`, `tests/test_retriever.py` and `tests/test_pipeline.py` | In part: no passage is longer than 1,400 characters, a unit longer on its own being cut again (S-25; OQ-057); both calls set their output limit, and the largest requests the limits allow are within 3,000 estimated tokens for text that needs no escaping (OQ-053). The retriever takes at most 6 passages (S-63; 8 under S-62) and 2,000 estimated tokens (OQ-058) |
| R-022 Answer time | Monitoring; `test_r022_...` in `tests/test_day_numbers.py` | In part (T-11): each written question's time to its result falls in one of 12 ranges with 10 and 30 seconds as bounds, from which the day's median and 95th percentile are read. The weekly figures wait on publication (OQ-027) |
| R-023 Memory | None | Not in force: nothing is deployed (S-75) |
| R-024 Sleeps when idle | `test_r024_...` in `tests/test_service.py`, `tests/test_telemetry.py`, `tests/test_retriever.py`, `tests/test_store_postgres.py`, `tests/test_updater.py` and `tests/test_release.py` | In part: the release command reads the writer's key and never the serving role's, and prints neither (T-21, S-68); building the application and setting up telemetry read no store, call nothing and send nothing. The Postgres store connects only when opened and leaves no connection after; a retrieval opens it once, after the embedding (S-30); the serving role has only the rights of S-42; at most five connections at once (S-38). The outbound traffic of a deployed service, and what follows a forced response, are T-11 and T-15 |
| R-025 The gate | `test_r025_...` in `tests/test_description.py`, `tests/test_package.py` and `tests/test_test_tools.py` | In part: the description names the test command, and that command installs its tools only from locks with hashes. Nothing is deployed, released or evaluated by the gate (S-75) |
| R-026 Question and answer text is kept only in the question log | `test_r026_...` in `tests/test_service.py` and `tests/test_telemetry.py`; `test_r026_r048_...` in `tests/test_service.py` | In part: with the question log on, the question's text is only in the log and an earlier turn's nowhere unless the rewrite repeats it (T-22); a follow-up sent with no earlier turns holds nothing of the request before it, the HTTP layer logs no text, and in production no question, turn, rewrite or answer text reaches telemetry (`tests/test_telemetry.py`). The database is T-11 |
| R-027 The visitor's address | `test_r027_...` in `tests/test_service.py` | In part: the address is read with platform's helper for Railway, no forwarding header or socket address is used, the server trusts no proxy header, and a request with no readable address is "unavailable" with no model call, in every environment (OQ-060). Depends on OQ-020, OQ-032 |
| R-028 One question per request | `test_r028_...` in `tests/test_pipeline.py` and `tests/test_service.py` | Met in tests: every text call of a request is made in one question; through the HTTP layer and platform's library against its fakes, one request counts one question and two count two |
| R-029 Models only through platform's library | `test_r029_...` in `tests/test_updater.py`, `tests/test_pipeline.py` and `tests/test_evals.py` | In part: the updater embeds, and the pipeline asks, through platform's library, proven against platform's fakes; the pipeline imports no other client. The eval entry points prepare and answer through it on the fakes; outside a dry run they use the development database, and without its two keys call nothing (S-37). The harness's dry run of the whole eval set passes |
| R-030 Embedded instructions change nothing | Eval groups E-2, E-5; `test_r030_...` in `tests/test_pipeline.py` | In part: the question, the turns and the passages are sent as the user message and never reach the rules; turns go to the first call only; a first output in neither form is a fault and is never shown. Whether a model follows a planted instruction is the eval's; no eval case yet |
| R-031 Requests from the site's pages only | `test_r031_...` in `tests/test_service.py` | In part: every response of both requests, whatever its status, and the browser's question before a request carry the permission to read only for an origin on the list (S-33); no cookie, no credentials. The site's one origin is `https://bok1c4.com` (C-006 version 0.6); the program that starts the service with it is T-14. Not proven in a browser |
| R-032 Eval cases come only from published material | Test | Not written |
| R-033 Telemetry | `test_r033_...` in `tests/test_telemetry.py` | In part: every request, a refused one and the ready check included, sends one trace through platform's helper to its fake receiver, with the kind of result, the counted calls (where known, OQ-063) and the time to the response; model calls are children of the request's span; after a forced response the trace is sent once the late call has ended. Not proven against the real store |
| R-034 Published operating numbers | `test_r034_...` in `tests/test_day_numbers.py`, `tests/test_store.py`, `tests/test_store_postgres.py`, `tests/test_service.py` and `tests/test_pipeline.py` | In part (T-11): a question for which a model call was answered adds to its day's row of its kind, within 5 seconds and never holding the response back; a refused request, one with no answered call, and one whose database could not be reached add nothing; after a forced response the question counts as unavailable with the calls known then. The view gives every day from the first row on, every kind, with zeros; a day's numbers (counts, units and calls per question, fallback answers, median and 95th percentile times from the ranges) are read from it. Proven on both stores. The path to the site is OQ-027 |
| R-035 Every eval case is run | `test_r035_...` in `tests/test_evals.py` and `tests/test_eval_set.py` | In part: the entry points each case is run through exist and return the output of C005-6, let the library's refusals reach the harness, and print nothing but each answer case's steps (S-60), with no key or address; checked against the harness's own rules. The eval set (`evals/eval-set.yaml`, 55 cases, stage A) passes the harness's dry run, and its groups and thresholds are the eval plan's. A real run prepares the pinned sources in the development database and runs its cases there, proven against the throwaway Postgres of C011-21; the eval command is named, so the gate's eval job runs every case on `main`. Not yet run for real |
| R-036 Retrieval finds the source | Eval group E-1; `test_r036_...` in `tests/test_store.py` and `tests/test_retriever.py` | In part: both stores' vector and text search, the text search by rare words (S-47; OQ-071), and the retriever that merges the two by rank (OQ-058). The `retrieve` entry point returns the documents found, best first, each once (S-35, S-53; `tests/test_evals.py`). The version command moves every expected source of the eval set to its repository's pin and fails a check on one that is not a passage's link (`tests/test_version_file.py`; OQ-069). The 40 cases of E-1 are written, each expected source a document at the pin (S-53; `tests/test_eval_set.py`). Run twice against real models: 22 of 40 by section, 33 of 40 by document (OQ-079) |
| R-037 Answers are short | Eval group E-2; `test_r037_...` in `tests/test_answer.py` and `tests/test_pipeline.py` | In part: lines beyond 1,200 characters are left out whole, also from a reply cut at the output limit, which is read up to the cut (S-63). No eval case yet |
| R-038 A request from elsewhere is refused before any model call | `test_r038_...` in `tests/test_request.py` and `tests/test_service.py` | Met in tests: another origin, no origin and a body not declared as JSON are refused by the HTTP layer before the body is read, with no model call and no count. The site's origins depend on OQ-032 |
| R-039 Production on the fixed checks, with what they do not measure disclosed | `test_r039_...` in `tests/test_startup.py`, `tests/test_serve.py` and `tests/test_disclosures.py` | In part: the service starts in production with this folder's eval set, in stage A (T-12, T-14, changed for S-66); a test reads the eval set and `evals/DISCLOSURES.md` together and fails unless, while no case names R-001 with a judged check, the disclosures say that no judge measures R-001 or R-008. The gate's side waits on the deploy step (OQ-043) |
| R-040 Failures are told apart | `test_r040_...` in `tests/test_results.py`, `tests/test_pipeline.py`, `tests/test_retriever.py` and `tests/test_service.py` | In part: the result takes no detail of a failure; a fault is retried once for the whole request; an index without this build's version or a database that cannot be reached is "unavailable" at retrieval, with the first call made and counted and no further call; no store is used before a model call was answered, and none for a question that is declined or refused by a limit (S-30). Proven on the in-memory store; an error the pipeline does not turn into a result is "unavailable" at the HTTP layer, its text shown and logged nowhere (`tests/test_service.py`). The Postgres store is T-05 |
| R-041 Removed sources leave the index | `test_r041_...` in `tests/test_store.py` | In part: on both stores, a source left out of a version cannot be found in it, and the older version is untouched. The updater is T-06 |
| R-042 A question ends within 60 seconds | `test_r042_...` in `tests/test_pipeline.py` and `tests/test_service.py` | In part: with less than 28 seconds of the 60 left no call, embedding or retry is started, and the result is "unavailable", or "no capacity" when the call that would have been retried ended so. The HTTP layer responds "unavailable" at second 55 of the request at the latest, leaving 5 seconds for the day's counts (S-39) and discards what ends later (`tests/test_service.py`) |
| R-043 Wake time | Monitoring; `test_r043_...` in `tests/test_day_numbers.py` and `tests/test_service.py` | In part (T-11): the service's own start time, to its first ready check, is added to the first row it writes; the time before the process starts is measured in T-15 (OQ-044) |
| R-044 The visitor's address is kept nowhere | `test_r027_...`, `test_r026_r044_...` and `test_r044_r048_...` in `tests/test_service.py`; `test_r044_r048_...` in `tests/test_question_log.py` | In part: no log entry holds the address, and the owner's command prints none (T-22); the address goes only to the handling of the question, the server writes no access log, and nothing the HTTP layer logs or prints holds it; the header that carries it is given to the telemetry helper to drop, and it is found in nothing sent (`tests/test_telemetry.py`). The database is T-11. The start program runs the server with its access log off and no trust in proxy headers (`tests/test_serve.py`) |
| R-045 No model is named in production | `test_r045_...` in `tests/test_pipeline.py` | In part: through platform's library against its fakes, set to production, no call names a model. The service's production configuration is T-10 and T-14 |
| R-046 A fake of the service for the site | `test_r046_...` in `tests/test_fake_service.py` | In part: the fake returns each of the seven results from its written list and the answer of the ready check (S-29), calls no model and listens on the loopback address only; nothing else in the package imports it; it refuses what the checks of R-011 and R-038 refuse, and a question that begins like one of its list and is not on it; it loads nothing beyond Python's standard library, and started with a delay it answers the ready check or every question no sooner (S-34). That the deployed service treats the fake's questions as ordinary ones is proven with the HTTP layer (T-10). Its form is to be agreed with `site` (OQ-045) |
| R-047 Old index versions are removed | `test_r047_...` in `tests/test_updater.py`, `tests/test_store.py`, `tests/test_store_postgres.py`, `tests/test_retriever.py`, `tests/test_service.py` and `tests/test_release.py` | In part: all five criteria on the in-memory store (OQ-059), and what removal needs of a store on both stores; a question's retrieval records the day (S-31), which the serving role may do. In production the release command removes them after a completed update and never after a failed one (T-21, S-68); it has not run in production |
| R-048 The question log | `test_r048_...` in `tests/test_question_log.py`, `tests/test_store.py`, `tests/test_store_postgres.py`, `tests/test_service.py`, `tests/test_serve.py`, `tests/test_release.py` and `tests/test_pipeline.py` | Built (T-22), off: an entry holds exactly R-048's fields, is written with the day's counts only when a model call was answered, and a failed write changes nothing the visitor sees; the switch is on only for exactly `on` in production; the serving role may insert and purge and do nothing else; every purge removes entries 12 days old or more (S-73), with each entry, each release and the owner's `purge`; the owner lists and deletes entries, and the command refuses CI. Not yet: platform's daily purge job, and the log switched on, which waits on the site's pages and the owner's word |

## Open questions

Full text in OPEN_QUESTIONS.md. Answered by the owner in chat on 2026-12-04
and written into the requirements above: OQ-006 (citations open the file on
GitHub), OQ-017 in part (all documents, with undecided things marked; the
profile and the list in this folder), OQ-018 (the browser calls the
service), OQ-022 (the answer appears all at once), OQ-027 in part (which
numbers), OQ-029 (no miss allowed on "does not know" and "declined"),
OQ-030 (the owner labels answers for the judge), and from the review:
OQ-026 (embedded instructions, S-6), OQ-034 (one shared daily share is
accepted for now), OQ-035 (no production deploy before the judged checks;
reversed by OQ-085, written in by S-66), OQ-085 (production on the fixed
checks) and OQ-036 (four judge calls a run).

These remain open and affect requirements:

| Question | About | Requirements that depend on it |
| --- | --- | --- |
| OQ-017 | The profile and the repository list are not written; how the site's pages are read | R-007, R-017 |
| OQ-019 | The database `platform` is to provide (C-011) | R-017 to R-019, R-024 |
| OQ-020 | The visitor's address header | R-027 |
| OQ-023 | Nothing is measured: wake time, answer time, units per question | R-022, R-043 |
| OQ-024 | What starts an index update, where it runs, and how production's index matches the version that passed | R-018 |
| OQ-025 | The memory budget | R-023 |
| OQ-027 | The path of the operating numbers to the site | R-034 |
| OQ-031 | Which model judges and what it costs; how the harness finds the thresholds table is agreed with `evals` but not yet in C-005 | R-025, R-039, the eval plan |
| OQ-032 | The service's public address and the site's origins; what stands in front of the service | R-027, R-031, R-038, C-006 |
| OQ-037 | What it costs when someone keeps the service awake | R-024, R-043 |
| OQ-033 | Every count, limit and threshold marked "starting value" is unmeasured | R-011, R-016, R-020 to R-023, R-036, R-037, R-042, R-043, the eval plan |

Starting values, approved with this spec: a question of at most 500
characters and 6 earlier turns of 4,000 characters together (R-011); 3 to 6
example questions (R-016); at most 3 counted calls a question (R-020);
3,000 estimated tokens in and 400 out per text call (R-021); 10 and 30
seconds (R-022) and 60 seconds (R-042); the case counts and thresholds of the eval plan other than
"no miss" on E-4 and E-5, which is the owner's (OQ-029); 34 of 40
retrieval cases (R-036). Added by the amendments: 256 MB (R-023); 1,200
characters (R-037); 30 seconds to wake (R-043); the factor of one and a
half and the ceiling of 750 units for an index update (R-019); 28 seconds
(R-042; 25 until S-39) and 45 seconds (R-024, R-033).

Proposed here and approved with the spec, not put to the owner on their own: a result with no citation
becomes "does not know" (R-002); a question in another language is declined
(R-010); a ready check (R-015); example questions kept by this project and
each one an eval case (R-016); the answer to a partly covered question
(R-001); earlier turns treated as untrusted input (R-030); the origin rule
and its stated limit (R-031); the two stages of the eval set, without and
with judged checks (eval plan).

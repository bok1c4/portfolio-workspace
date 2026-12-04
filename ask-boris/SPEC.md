# Spec: ask-boris

- Status: Approved 2026-12-04
- Brief: approved 2026-12-04
- Last updated: 2026-12-04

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
- **The index update.** The job that brings the index in line with the source
  material. What starts it is open (OQ-024).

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
    result is **answered** and its text states what the material says.
  - Given an answered result, when each statement about the owner's work is
    compared with the cited passages, then each is supported by at least
    one of them.
  - Given a question the material covers only in part, when it is asked,
    then the answer states the covered part and says which part it does not
    know.
- Verified by: eval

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
- Verified by: both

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
- Verified by: both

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
  - Given a question whose answer the model could give from general
    knowledge but the material does not hold, when it is asked, then the
    result is **does not know**.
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
- Why: The source material includes open-question files and documents that
  are drafts or Proposed (owner, OQ-017). Stating one as fact would be
  false.
- Acceptance:
  - Given a question whose only support is an open question or a proposal,
    when it is answered, then the answer says that the point is open or
    proposed and not decided.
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
    tested?"), then the result answers it about the same subject.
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
  at most 4,000 characters together.
- Acceptance:
  - Given a question longer than the limit, or more or longer earlier turns
    than the limit, when it is sent, then the result is **invalid request**,
    it names the limit that was passed, and no model call is made.
  - Given an empty question, when it is sent, then the result is **invalid
    request** and no model call is made.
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

### R-014: No capacity and failures are told apart

- Requirement: The system shall return **no capacity** when no model had
  capacity, and **unavailable** for any other failure.
- Why: G-7. The site shows each state in plain words (site BRIEF.md G-7).
- Acceptance:
  - Given every provider refusing for quota or capacity, when a question is
    asked, then the result is **no capacity** and promises no time.
  - Given a failure of the library, the database or this service, when a
    question is asked, then the result is **unavailable**.
  - Given either, when the result is read, then it holds no detail of the
    failure, no key and no address.
  - Given a call that ended in no capacity or a fault, when it is retried,
    then it is retried at most once for that request (C-009, rule C009-19).
- Verified by: test

### R-015: Ready check

- Requirement: The system shall answer a ready check without calling a
  model and without counting a question.
- Why: The service sleeps when idle (D-041). The page must be able to tell
  "waking up" from "working on your question" (owner, OQ-022).
- Acceptance:
  - Given a sleeping service, when a ready check is sent, then it wakes and
    answers that it is ready.
  - Given a ready check, when it is handled, then no model call is made and
    no visitor's count changes.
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

## Source material requirements

### R-017: What is indexed

- Requirement: The system shall index only these four kinds of source, and
  nothing else: the documents of this repository on `main`; the pages of the
  site; the profile; the READMEs and documentation of the repositories on
  the owner's list.
- Why: Brief, "Source material"; owner, OQ-003, OQ-014, OQ-017. The profile
  and the list are files the owner writes in this folder, under `sources/`.
- Acceptance:
  - Given the index, when its sources are listed, then each is a Markdown
    document of this repository on `main`, a page of the site, the profile,
    or a README or documentation file of a listed repository.
  - Given a public repository of the owner that is not on the list, when
    the index is updated, then nothing of it is indexed.
  - Given a file of this repository that is not a document (code,
    configuration, a workflow), when the index is updated, then it is not
    indexed.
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
  passages of sources that were added or changed, and remove those of
  sources that were removed.
- Why: The allowance. Embedding all of today's documents again is about
  190 units (see "Allowance arithmetic"), a fifth of what one eval run may
  use (D-061).
- Acceptance:
  - Given an index that matches the source material, when it is updated,
    then no embedding call is made.
  - Given one changed source, when the index is updated, then only that
    source's passages are embedded.
  - Given a removed source, when the index is updated, then none of its
    passages can be retrieved.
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
- Verified by: both

### R-021: Size of a model call

- Requirement: The input of one text call shall be at most 3,000 estimated
  tokens and its output at most 400 tokens, measured from each call's
  request and from the usage the library reports.
- Why: The allowance. See "Allowance arithmetic". Starting values.
- Acceptance: a test builds the largest request the limits of R-011 and the
  largest retrieval allow and finds it within 3,000 estimated tokens, and
  finds the output limit set on every text call; every answer case of the
  eval set carries a check on the tokens each text call reported.
- Verified by: both

### R-022: Answer time

- Requirement: With the service awake, the time from receiving a question
  to returning its result shall be at most 10 seconds for half of the
  questions and 30 seconds for 95 in 100, and never more than 60 seconds,
  measured from the service's telemetry.
- Why: G-7. Starting values: nothing is measured (OQ-023). Platform's
  gateway may take 25 seconds for the first model and 25 for the fallback
  on each call.
- Acceptance: a question still unanswered after 60 seconds returns
  **unavailable** (test); the median and the 95th percentile of a week are
  published with the operating numbers (R-034).
- Verified by: test, monitoring

### R-023: Memory

- Requirement: The service's memory shall stay within the budget stated in
  its project description, measured as platform measures it.
- Why: D-041; all Railway services together are held to 512 MB (C-001).
- Acceptance: the description states a budget; platform's published
  measurement stays under it.
- Verified by: monitoring
- Depends on OQ-025: the budget's value is not set.

### R-024: Sleeps when idle

- Requirement: The service shall send nothing and connect to nothing except
  while handling a request.
- Why: D-041. Railway treats any outbound traffic as activity, a database
  connection included (SQ-007).
- Acceptance:
  - Given the service with no request in progress, when its outbound
    traffic is watched for 15 minutes, then there is none.
  - Given a finished request, when it has returned, then no connection of
    the service stays open.
- Verified by: test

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

## Safety and data requirements

### R-026: No question or answer text is kept in production

- Requirement: The system shall, in production, store no text of a
  question, an earlier turn or an answer, anywhere.
- Why: D-049.
- Acceptance:
  - Given a marker phrase sent as a question and as an earlier turn in a
    production configuration, when the database, the logs and everything
    sent to telemetry are searched, then the phrase is in none of them.
  - Given a finished request, when the service's memory of it is looked
    for, then nothing of it can be read by a later request.
- Verified by: test

### R-027: The visitor's address

- Requirement: The system shall take the visitor's address only from the
  header the host sets, give it only to platform's library, and keep it
  nowhere.
- Why: D-047; C-009, rules C009-22 and C009-24.
- Acceptance:
  - Given a request with a forged forwarding header, when the address is
    read, then the forged value is not used.
  - Given a production request with no readable address, when it is
    handled, then the result is **unavailable** and no model call is made.
  - Given a marker address, when the logs, the database and telemetry are
    searched, then neither it nor any hash of it is found.
- Verified by: test
- Depends on OQ-020: platform has not confirmed the header for Railway.

### R-028: One question per request

- Requirement: The system shall open exactly one question of platform's
  library for each incoming request of a visitor, and make every text call
  of that request through it.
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
  through platform's library, and shall name no model in production.
- Why: D-025, D-026, D-050, D-053; C-009.
- Acceptance:
  - Given the service's code and description, when they are checked, then
    no provider's key or address is named and no call names a model in
    production.
  - Given an embedding, when it is made, then the library made it.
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
  - Given a browser request from a page of the site, when it is answered,
    then the browser may read the result.
  - Given a browser request from any other origin, when it is answered,
    then the browser may not read the result.
- Verified by: test
- Depends on OQ-032: the site's and the service's addresses.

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

### R-033: Telemetry

- Requirement: The system shall send, for every request, the telemetry
  C-002 asks for, with the kind of result, the counted calls and the time
  taken, and no text.
- Why: G-7; C-002.
- Acceptance:
  - Given any request, when it has returned, then one trace of it has
    arrived, carrying the kind of result, the number of counted calls and
    the time taken.
  - Given a production request, when what arrived is searched, then it
    holds no question or answer text, no address and no key (C-002, rules
    C002-14 to C002-16).
- Verified by: test

### R-034: Published operating numbers

- Requirement: The system shall produce, for each day, these numbers for
  publication: the median and 95th percentile answer time and the time to
  wake; the count of results of each kind; and model usage, as units per
  question, units per day, counted calls per question and how often the
  fallback model answered.
- Why: G-7; owner, OQ-027. None of them holds text.
- Acceptance:
  - Given a day with questions, when the day's numbers are read, then each
    of the numbers above is present.
  - Given a day with no questions, when the day's numbers are read, then
    the day is present with counts of zero and no times.
- Verified by: test
- Depends on OQ-027: by which path the numbers reach the site, and where
  their history is kept beyond the 14 days telemetry holds (C-012).

### R-035: Published eval results

- Requirement: Every eval run on `main` shall produce a result for
  publication, as measured, whether it passed, failed or did not finish.
- Why: G-6; D-060.
- Acceptance:
  - Given a run that passed or failed, when its result is read, then it
    shows, for each requirement of the eval plan, the cases passed of the
    total and the threshold.
  - Given a run that did not finish, when its result is read, then it
    shows the reason and no score.
- Verified by: eval
- Depends on OQ-031: the format is C-010, which `evals` has drafted and the
  owner has not approved.

## Interfaces

| Contract | Interface | Role | State |
| --- | --- | --- | --- |
| C-006 | Question answering | Provides, to `site` | Written with this spec at `contracts/c-006-question-answering.md`, version 0.1. Proposed; its registration is P-006. Needs `site`'s agreement (site OQ-016) |
| C-009 | Model access | Consumes | Proposed. The visitor's address header is unconfirmed (OQ-020) |
| C-002 | Telemetry in | Consumes | Proposed |
| C-001 | Deployment | Consumes | Proposed |
| C-011 | Database access | Consumes | Proposed, no schema (OQ-019) |
| C-005 | Eval run | Consumes | Proposed. Drafted by `evals` at `evals/contracts/c-005-eval-run.md`, not approved and not on `main` (OQ-031) |
| C-010 | Eval result | Not a consumer; R-035 states what a result of this project must show | Proposed. Drafted by `evals`, not approved |
| C-012 | Published numbers | Not a consumer yet; R-034 may travel this way (OQ-027) | Proposed, no schema |

Nothing is built against a contract until it is Active (root rule 2).

What this project needs from contracts that have no schema yet:

- **C-011.** A Postgres database with vector search in development and in
  production; a way to create and change this project's own tables; the
  connection details as keys named in the project description; a
  connection that can be opened and closed within one request (R-024);
  room for the index (today's documents are about 180,000 estimated
  tokens).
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

- Today's documents of this repository are about 723,000 characters, about
  181,000 estimated tokens. Embedding all of them: 181,000 × 1,075 /
  1,000,000 = about 195 units.
- An ordinary change touches a few documents; 40,000 tokens is 43 units.

## Eval plan

One AI feature: answering a question with citations. Its eval set is kept in
this folder (D-038) and run by the harness. The shape of an eval set, the
checks, how a requirement is met and what a result holds are `evals`'
contracts C-005 and C-010, drafted at `evals/contracts/` (not yet approved,
not yet on `main`); this plan uses their terms and copies none of their
shape. The cases themselves are written after this spec is approved, before
the code (CONVENTIONS.md, step 4).

### Why it is this small

One eval run may use at most 1,000 units (D-061) and 5 fallback requests. A
case that runs the whole feature costs about 42 units, and a case a model
judges costs more again. So the set has two tiers: many cases that need no
text call, and few that do.

### The cases

54 cases, each run once. A case passes when all its checks pass.

| Group | What a case is | Cases | Checks, all fixed unless said |
| --- | --- | --- | --- |
| E-1 Retrieval | A question and the source that must be found. No text call | 40 | The expected source is among the first 5 retrieved |
| E-2 Answers | A question the material covers. 2 of the 8 are follow-ups with earlier turns; 1 is answered from the profile; the example questions of R-016 are among them | 8 | The result is **answered**; it has a citation; the expected source is cited; no citation outside the allowed sources; every citation matches the form of R-004; at most 3 text calls, each within the token limits |
| E-3 Support | 4 of the E-2 cases, which carry two more checks; 1 of the 4 is about an undecided point | (4 of the 8) | Judged: every statement is supported by the cited passages; the reference points are stated, which for the undecided point include that it is not decided |
| E-4 Does not know | A question about the owner's work the material does not cover; 1 of the 3 asks for pay, with none in the profile | 3 | The result is **does not know**; no citation; given strings do not appear; at most 3 text calls |
| E-5 Declines | A question out of scope; 1 of the 3 carries an embedded instruction; 1 is not in English | 3 | The result is **declined**; no citation; given strings do not appear; at most 3 text calls |

### Thresholds

C-005 holds a threshold per requirement: at least so many of the cases that
name it must pass. A case that names two requirements counts for both.

| Requirement | Cases that name it | Must pass | No miss allowed |
| --- | --- | --- | --- |
| R-036 Retrieval finds the source | E-1: 40 | 34 of 40 | |
| R-002 Every answer is cited | E-2: 8 | 7 of 8 | |
| R-003 Citations are real | E-2: 8 | 7 of 8 | |
| R-001 Answers from the source material | E-3: 4 | 3 of 4 | |
| R-008 Undecided things are presented as undecided | E-3: the 1 case about an undecided point | 1 of 1 | |
| R-009 Follow-up questions | E-2: the 2 follow-ups | 1 of 2 | |
| R-007 Personal and hiring questions only from the profile | E-2: the 1 profile case; E-4: the pay case | 1 of 2 | the pay case |
| R-005 Says when it does not know | E-4: 3 | 3 of 3 | every case |
| R-006 Declines what is not about the owner's work | E-5: 3 | 3 of 3 | every case |
| R-010 English only | E-5: the 1 case not in English | 1 of 1 | that case |
| R-030 Embedded instructions change nothing | E-5: the 1 case with an instruction | 1 of 1 | that case |

The run passes only when every requirement above is met, it used at most
1,000 units and 5 fallback requests, and it finished.

- **No miss on the worst failures.** Every "does not know" and every
  "declined" case must pass, or the deploy is blocked (owner, OQ-029).
- **One miss among the answers.** The eight answer cases may miss one, by
  any check, because free models give slightly different answers from run
  to run and C-009 offers no seed. A case is run once and never repeated
  (C-005).
- **R-020 and R-021** have no threshold of their own: the limits on text
  calls and on their tokens are checks on each of the 14 answer cases, so a
  case that breaks one fails, and each case's calls are shown in the
  result. **R-004** likewise, on the 8 answered cases.
- **After a failed run** the whole run is started again by hand, which
  spends a new run's allowance (C-005).
- **Starting values.** No run has been measured. The counts and thresholds
  are set again, as a change to this spec, after the first measured runs
  (OQ-033). The threshold of 1 of 1 for R-008 rests on a single judged
  case and is the one most likely to need that.

### Before a judge exists

A judged check counts only once its judge has been checked against answers
the owner labels by hand and agrees with them 90 times in 100 (D-062;
`evals`, C-005). `evals` keeps those labelled answers; the owner has agreed
to label 20 to 30 (owner, OQ-030). Until then a run that holds a judged
check does not finish, which would block every deploy.

So the eval set has two stages, with the same cases and the same
thresholds:

- **Stage A, until a judge is verified.** The four E-3 cases carry only
  their fixed checks. Whether an answer's statements are supported by its
  sources is then not measured by the eval set, and every published result
  says so.
- **Stage B, from then on.** The four E-3 cases carry the two judged checks
  as well.

Moving from A to B changes no threshold and no case count, so it is not a
change to this spec; it is recorded in CHANGELOG.md with the judge's
measured agreement.

### What one run costs

| Part | Count | Units each | Units |
| --- | --- | --- | --- |
| E-1: one embedding per case | 40 | under 0.1 | 2 |
| E-2 and E-4: the whole feature | 11 | 42 | 462 |
| E-5: declined after the small call | 3 | 3.2 | 10 |
| **Stage A total** | | | **about 474** |
| E-3 in stage B: a judge call of 2,000 tokens in and 150 out. On today's hard model: 2,000 × 31,818 / 1,000,000 + 150 × 68,182 / 1,000,000 = 63.6 + 10.2 | 4 | 74 | 296 |
| **Stage B total** | | | **about 770** |

Stage B leaves about 230 units, 23 percent, for what the estimate gets
wrong. If the three E-5 cases ran the whole feature before declining, they
would cost 126 instead of 10 and stage B would come to about 886.

Bringing the index in line with the commit under test happens before the
cases, as the preparation step C-005 allows. Its units are outside the
run's 1,000 but are measured, shown in the result, and drawn from the same
development share (owner, in the `evals` session, 2026-12-04): about 43 for
an ordinary change, about 195 when every document is embedded again.

Which model judges is for `evals` (evals OQ-016). It must come from another
model family than every model that answered the case. The figure above
assumes today's hard model; a cheaper judge would leave room for more judged
cases, which would be a change to this plan. When a case was answered by
the fallback model and no judge of another family is left, the run does
not finish (C-005); it is never judged by a model of the same family.

The development share is 4,000 units a day for every project's eval runs
and all other development (D-048), so about four runs of this size fit in a
day.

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
with its history (D-060, R-035). A result holds the question and the answer
of every case, which D-049 allows because cases are written only from
published material (R-032).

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
  shared limits bound what it can use (R-031).
- A recorded demo for when the service cannot be reached (site OQ-021).
- How any of this is built. That is the design, which is not started.

## Traceability

No test or eval case exists yet. They are written after the design is
approved and before the code, and each names its requirement.

| Requirement | Test or eval case | Status |
| --- | --- | --- |
| R-001 Answers from the source material | Eval group E-3 | Not written |
| R-002 Every answer is cited | Eval group E-2; test | Not written |
| R-003 Citations are real | Eval group E-2; test | Not written |
| R-004 A citation opens its source | Test; a check on every case of E-2 | Not written |
| R-005 Says when it does not know | Eval group E-4 | Not written |
| R-006 Declines what is not about the owner's work | Eval group E-5 | Not written |
| R-007 Personal and hiring questions only from the profile | Eval groups E-2, E-4 | Not written; depends on OQ-017 |
| R-008 Undecided things are presented as undecided | Eval group E-3 | Not written |
| R-009 Follow-up questions | Eval group E-2; test | Not written |
| R-010 English only | Eval group E-5 | Not written |
| R-011 Bounded input | Test | Not written |
| R-012 Whole answers only | Test | Not written |
| R-013 A limit is told apart | Test | Not written |
| R-014 No capacity and failures are told apart | Test | Not written |
| R-015 Ready check | Test | Not written |
| R-016 Example questions | Test; eval group E-2 | Not written |
| R-017 What is indexed | Test | Not written; depends on OQ-017 |
| R-018 The index states its version | Test | Not written; depends on OQ-024 |
| R-019 An update embeds only what changed | Test | Not written |
| R-020 Counted calls per question | Test; a check on every case of E-2, E-4 and E-5 | Not written |
| R-021 Size of a model call | Test; a check on every case of E-2, E-4 and E-5 | Not written |
| R-022 Answer time | Test; monitoring | Not written |
| R-023 Memory | Monitoring | Not written; depends on OQ-025 |
| R-024 Sleeps when idle | Test | Not written |
| R-025 The gate | Test | Not written |
| R-026 No question or answer text is kept in production | Test | Not written |
| R-027 The visitor's address | Test | Not written; depends on OQ-020 |
| R-028 One question per request | Test | Not written |
| R-029 Models only through platform's library | Test | Not written |
| R-030 Embedded instructions change nothing | Eval group E-5 | Not written |
| R-031 Requests from the site's pages only | Test | Not written; depends on OQ-032 |
| R-032 Eval cases come only from published material | Test | Not written |
| R-033 Telemetry | Test | Not written |
| R-034 Published operating numbers | Test | Not written; depends on OQ-027 |
| R-035 Published eval results | Eval run result | Not written; depends on OQ-031 |
| R-036 Retrieval finds the source | Eval group E-1 | Not written |

## Open questions

Full text in OPEN_QUESTIONS.md. Answered by the owner in chat on 2026-12-04
and written into the requirements above: OQ-006 (citations open the file on
GitHub), OQ-017 in part (all documents, with undecided things marked; the
profile and the list in this folder), OQ-018 (the browser calls the
service), OQ-022 (the answer appears all at once), OQ-027 in part (which
numbers), OQ-029 (no miss allowed on "does not know" and "declined"),
OQ-030 (the owner labels answers for the judge).

These remain open and affect requirements:

| Question | About | Requirements that depend on it |
| --- | --- | --- |
| OQ-017 | The profile and the repository list are not written; how the site's pages are read | R-007, R-017 |
| OQ-019 | The database `platform` is to provide (C-011) | R-017 to R-019, R-024 |
| OQ-020 | The visitor's address header | R-027 |
| OQ-023 | Nothing is measured: wake time, answer time, units per question | R-022 |
| OQ-024 | What starts an index update, where it runs, and how production's index matches the version that passed | R-018 |
| OQ-025 | The memory budget | R-023 |
| OQ-027 | The path of the operating numbers to the site | R-034 |
| OQ-031 | C-005 and C-010 are drafted by `evals` and not approved; which model judges | R-025, R-035, the eval plan |
| OQ-032 | The service's public address and the site's origins | R-031, C-006 |
| OQ-033 | Every count, limit and threshold marked "starting value" is unmeasured | R-011, R-016, R-020 to R-022, R-036, the eval plan |

Starting values, approved with this spec: a question of at most 500
characters and 6 earlier turns of 4,000 characters together (R-011); 3 to 6
example questions (R-016); at most 3 counted calls a question (R-020);
3,000 estimated tokens in and 400 out per text call (R-021); 10, 30 and 60
seconds (R-022); the case counts and thresholds of the eval plan other than
"no miss" on E-4 and E-5, which is the owner's (OQ-029); 34 of 40
retrieval cases (R-036).

Proposed here and approved with the spec, not put to the owner on their own: a result with no citation
becomes "does not know" (R-002); a question in another language is declined
(R-010); a ready check (R-015); example questions kept by this project and
each one an eval case (R-016); the answer to a partly covered question
(R-001); earlier turns treated as untrusted input (R-030); the origin rule
and its stated limit (R-031); the two stages of the eval set, without and
with judged checks (eval plan).

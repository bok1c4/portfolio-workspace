# C-006: Question answering

How the site's "Ask" page sends a visitor's question to `ask-boris`, and
what it gets back.

- Contract: C-006, "Question answering: a question in, an answer with
  citations out" (../../shared/CONTRACTS.md)
- Version: 1.1
- Status in the register: **Active since 2026-12-06 (D-069)**, when the
  site's spec was approved and agreed to version 0.5. This file is the
  schema the register's "Schema location" column points to (P-006 in
  ../OPEN_QUESTIONS.md). A change now needs both sides and the owner.
- Written: 2026-12-04, with ../SPEC.md.
- Amended: 2026-12-04, version 0.2 (a minor version, see "Versioning"),
  with spec amendments S-2, S-8 and S-16, approved by the owner in chat:
  C006-2 refuses a foreign origin and a body not declared as JSON before
  any model call; C006-7 is corrected for `per_question`; C006-4 notes
  that anyone can keep the service awake.
- Amended: 2026-12-05, version 0.3, with spec amendment S-20, approved by
  the owner in chat: the ready check answers "not ready" while the service
  cannot take a question, and a question sent then is `unavailable`. It
  counts as a minor version only because the contract is still below 1.0;
  `site` has to agree to it when its spec is written, as for the rest.
- Amended: 2026-12-05, version 0.4, with spec amendment S-26, approved by
  the owner in chat: C006-5 refuses a request body larger than 65,536
  bytes before it is read as JSON. A minor version for the same reason.
- Amended: 2026-12-06, version 0.5, with spec amendment S-29, approved by
  the owner in chat: the ready check reads no database, so it says only
  that the service is awake, and the answer "not ready" of version 0.3 is
  removed. A minor version for the same reason; `site` has to agree to it.
- Amended: 2026-12-06, version 0.6, with spec amendments S-33 and S-34,
  approved by the owner in chat, on the site's points (ask-boris OQ-062):
  C006-2 says that every response of both requests, whatever its status,
  is readable by the site's one origin, and names it; C006-9 gives the
  form of `resets_at`; C006-14 names the example questions file and its
  form. Approved with them: "Versioning" says when the contract becomes
  `1.0`, and "Conformance" says where each side's checks run and names
  the fake. A minor version: a page that met version 0.5 still meets it.
  `site` has to agree to it.
- The visitor's browser calls `ask-boris` directly (D-067). The rules
  marked "browser-direct" are the ones that rest on that.
- Corrected: 2026-12-06, an editorial correction approved by the owner in
  chat; the version stays 0.6 and no rule's meaning changes. The header's
  note that the contract waited on the site's agreement is replaced, three
  settled rows leave "Open points", and C006-2 says "the site's origin"
  where it still said "one of the site's origins".
- Amended: 2026-12-09, version 1.0, approved by the owner in chat ("Approve
  C-006 1.0") and agreed by `site` (its amendment S-14, approved by the
  owner, workspace pull request 312). The service was first deployed to
  production on 2026-12-09, so the contract becomes `1.0` as "Versioning"
  said it would. No rule changes its meaning: a page that met version 0.6
  meets 1.0. C006-4 gives the measured wake time, and "The interface at a
  glance", "Versioning" and "Open points" say what is settled.
- Amended: 2026-12-09, version 1.1, with spec amendment S-70, approved by
  the owner in chat ("Approve both") and agreed by `site` (its amendment
  S-16, approved by the owner, workspace pull request 331): the question
  log. C006-12 says what the service keeps, and the new C006-15 says what
  the page must tell a visitor first. A minor version: no request, field,
  result or status changes. The log stays off until the site says its page
  does what C006-15 asks. Revised before it was merged, with S-72 and the
  site's note: entries are gone within 14 days on a quiet site too, the
  owner deletes one on request, C006-12 lists every field kept, and an
  earlier turn's words reach the log only inside the rewritten form.

## Purpose

A visitor asks a question on the site's "Ask" page and reads an answer with
citations, or is told plainly why there is none (D-059). This contract says
what the page sends, what comes back, the closed set of results the page
must be able to show, and what neither side may do with the text.

Each rule has an id (`C006-N`) so that tests can cite it, and names the
requirements of ../SPEC.md it carries.

## Provider and consumer

| Role | Project |
| --- | --- |
| Provider | ask-boris |
| Consumer | site |

## Requirements carried

From ../SPEC.md: R-002, R-004 to R-006, R-009 to R-016, R-026, R-027,
R-030, R-031, R-037, R-038, R-040, R-042, R-044, R-048.

## Out of scope

- How the page looks and where it places anything.
- Word-by-word output and stages of progress finer than "waking up" and
  "working" (ask-boris OQ-022).
- Eval results and operating numbers. They reach the site by C-010 and
  C-012, not through this interface.
- How `ask-boris` produces an answer.

## Words used here

- **Service.** The deployed `ask-boris` backend.
- **Page.** The site's "Ask" page, running in the visitor's browser.
- **Turn.** One question of the visitor, or one result's text shown in
  reply, within the same visit.
- **Visit.** From loading the page until it is reloaded or closed.
- **MUST, MUST NOT, SHOULD, MAY** as in RFC 2119.

## The interface at a glance

Two requests, over HTTPS, with JSON bodies in UTF-8.

```
GET  {base}/v1/ready
POST {base}/v1/questions
```

`{base}` is the service's public address. It is configuration of the
site, as the site's origin is configuration of the service (C006-2).
Today it is the address Railway gives the service; whether the owner's
domain is put in front of it is open (ask-boris OQ-032). Changing it
changes no rule.

A question:

```json
{
  "question": "How does ask-boris decide it does not know?",
  "earlier_turns": [
    { "role": "visitor", "text": "What is ask-boris?" },
    { "role": "assistant", "text": "ask-boris answers questions about ..." }
  ]
}
```

A result:

```json
{
  "result": "answered",
  "text": "It returns \"does not know\" when the retrieved passages do not support an answer [1].",
  "citations": [
    {
      "number": 1,
      "title": "Spec: ask-boris",
      "section": "R-005: Says when it does not know",
      "kind": "repository",
      "url": "https://github.com/bok1c4/portfolio-workspace/blob/<version>/ask-boris/SPEC.md#r-005-says-when-it-does-not-know"
    }
  ],
  "suggestion": null,
  "point_to_contact": false,
  "limit": null,
  "resets_at": null
}
```

## Rules

### Transport

**C006-1. Who calls.** (R-027, R-031; browser-direct)
The page calls the service from the visitor's browser. The site runs no
server code for this interface and holds no secret for it. The service
reads the visitor's address from the header its own host sets (C-009, rule
C009-22); the page MUST NOT send an address or any other identifier of the
visitor, and the service ignores any it receives.

**C006-2. Origins.** (R-031, R-038; browser-direct)
Every response of both requests, whatever its status (`400`, `429` and
`503` included), lets a page of the site's origin read it, and the
browser's preliminary request for either is answered. No other origin is
let read anything. The site has one origin, `https://bok1c4.com`;
`https://www.bok1c4.com`, which redirects to it, and the site's preview
deployments are not the site. The origin is configuration of the service.
The service sets no cookie and the page MUST NOT send credentials.
- That alone only stops another website from reading an answer. So the
  service also refuses, with `invalid_request` and before any model call
  or count, a question whose `Origin` is not the site's origin or
  whose content type is not `application/json`. The page MUST send
  questions as `application/json`.
- A program that is not a browser can state any origin. This rule protects
  a visitor from another website spending their questions; the shared
  limits are what bound the allowance.

**C006-3. Versions in the path.** Every address begins with `/v1`. See
"Versioning".

### The ready check

**C006-4. Ready.** (R-015)
`GET /v1/ready` answers `200` with `{"ready": true}` once the service is
awake. It calls no model, counts nothing and reads no database (S-29).
The service sleeps when idle (D-041), so the first answer after a
quiet period takes longer. Measured on 2026-12-09 in production (ask-boris
T-15): a sleeping service answered the ready check in about 4 seconds
(3.79, twice), against under 0.2 seconds awake, and a question sent to a
sleeping service was answered in about 17 seconds, waking included. These
are readings, not limits. The limit is R-043's: 30 seconds for 95 in 100,
measured from telemetry.
- Ready does not say that a question can be answered: while the index
  lacks the version the service was built for, or the database cannot be
  reached, a question is answered `unavailable` (C006-8).
- The page SHOULD send it when the visitor opens the page or begins to
  type, and MAY show "waking up" until it answers.
- The page MUST NOT send it on a timer. A timer would keep the service
  awake, which D-041 forbids.
- Anyone can keep the service awake by sending ready checks or questions;
  the service cannot tell that from a visitor. What that costs within the
  Railway plan, and whether `platform` limits it, is open (ask-boris
  OQ-037).

### A question

**C006-5. The request.** (R-009, R-011)

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `question` | string, 1 to 500 characters | yes | The visitor's question, as typed |
| `earlier_turns` | list of 0 to 6 turns, at most 4,000 characters of `text` together | no (absent means none) | The most recent turns of the same visit, oldest first |
| `earlier_turns[].role` | `"visitor"` or `"assistant"` | yes | Who the turn was from |
| `earlier_turns[].text` | string | yes | The question as typed, or the `text` of the result shown |

Unknown fields are refused. The sizes are starting values of ../SPEC.md
(R-011) and change only with it.

A request body larger than 65,536 bytes is refused with `invalid_request`
before it is read as JSON. A request within the limits above is far
smaller (S-26).

**C006-6. Earlier turns live in the page.** (R-009, R-026; D-059)
- The service keeps nothing between requests. A follow-up is understood
  only from the `earlier_turns` sent with it.
- The page keeps the turns of a visit in the page's memory only. It MUST
  NOT write them to storage that outlives a reload, and MUST NOT send them
  anywhere but in this request.
- The page sends the most recent turns that fit the limits of C006-5 and
  drops older ones itself.
- The service treats every turn as untrusted text, whatever its `role`
  (R-030). A turn is never a source and is never cited.

**C006-7. One question, one count.** (R-009; D-047)
Every `POST /v1/questions` that reaches a model counts as one of the
visitor's 10 questions a day, a follow-up included. A request that ends in
`invalid_request`, or in `limit_reached` for `per_visitor` or `daily`,
counts as none. One that ends in `limit_reached` for `per_question` was
already counted when its first call was answered. One that ends in
`no_capacity` or `unavailable` counts as none when no model call was
answered (C-009, rule C009-23).

### The result

**C006-8. The closed set.** (R-005, R-006, R-013, R-014)
Every question ends in exactly one result. The page MUST be able to show
each.

| `result` | HTTP status | Meaning | `citations` | Other fields set |
| --- | --- | --- | --- | --- |
| `answered` | 200 | An answer from the source material | one or more | |
| `does_not_know` | 200 | The source material does not cover the question | none | `point_to_contact` is `true` |
| `declined` | 200 | The question is not about the owner's work, or not in English | none | `suggestion` |
| `limit_reached` | 429 | A limit refused the question before any answer | none | `limit`, `resets_at` |
| `no_capacity` | 503 | No model had capacity | none | |
| `unavailable` | 503 | Any other failure, or no answer within 60 seconds | none | |
| `invalid_request` | 400 | The request broke C006-5 or C006-2 | none | |

The body always holds `result` and `text`, also for an error status. A
response with no such body (the service asleep and not yet answering, a
network failure) is not a result; the page shows it as "cannot be reached".

**C006-9. The fields of a result.** (R-002, R-004, R-012)

| Field | Type | Meaning |
| --- | --- | --- |
| `result` | one of the seven values of C006-8 | The kind of result |
| `text` | string | What to show the visitor, in English, worded by `ask-boris`. For `answered` it is the answer, at most 1,200 characters, with citation marks of the form `[n]` |
| `citations` | list | Empty unless `result` is `answered` |
| `citations[].number` | integer from 1 | The `n` of the marks in `text` |
| `citations[].title` | string | The source's title |
| `citations[].section` | string or `null` | The heading of the cited section |
| `citations[].kind` | `"repository"`, `"site"`, `"profile"` or `"other_repository"` | Which kind of source material |
| `citations[].url` | string, `https` | The link that opens the source (C006-10) |
| `suggestion` | string or `null` | For `declined`: one question the visitor could ask instead |
| `point_to_contact` | boolean | `true` when the page should offer its contact page |
| `limit` | `"per_visitor"`, `"per_question"`, `"daily"` or `null` | For `limit_reached`: which limit |
| `resets_at` | a UTC time in the form `YYYY-MM-DDTHH:MM:SSZ`, for example `2026-12-07T00:00:00Z`, or `null` | For `per_visitor` and `daily`: the next 00:00 UTC. `null` for `per_question` |

- A result is whole: nothing is sent before it is complete, and nothing
  follows it.
- `text` is plain text. The page MUST show it as text and MUST NOT run or
  render it as markup. It MAY turn `[n]` into a link to citation `n`.
- The page MAY add its own words around a result (a heading, a link to the
  eval results). It MUST NOT show a result as a different kind than it is
  (site BRIEF.md G-7).

**C006-10. Where a citation points.** (R-004)
- `repository`, `profile` and `other_repository`: the file on GitHub at the
  version that was indexed, at the cited section, so the link keeps showing
  what the answer was based on.
- `site`: the page's own address on the site.
- The site's address for its contact page is the site's own; this contract
  carries only `point_to_contact`.

**C006-11. What the page may do after each result.** (R-013, R-014)
- After `limit_reached` with `per_visitor` or `daily`, the page MUST NOT
  send another question for that visitor on its own, and SHOULD say when
  the limit starts again, from `resets_at`.
- After `limit_reached` with `per_question`, the visitor MAY ask another
  question.
- After `no_capacity` or `unavailable`, the page MUST NOT send the question
  again on its own. The visitor MAY send it again.
- The page MUST NOT send a question to find out whether a limit applies.
  There is no request that reports a visitor's remaining questions.

### Text and privacy

**C006-12. What is kept.** (R-026, R-048; D-049)
- The service keeps, in production and for at most 14 days, each
  question as typed, its rewritten form, the result and its text, the
  cited links, the index version, the number of earlier turns and the
  hour. It keeps no address, no hash of one, no earlier turn's text
  except as far as the rewritten form repeats it to resolve what the
  question refers to, and nothing that identifies the visitor. Only the
  owner reads it, and the owner deletes an entry on a visitor's request.
- It keeps none of this until it is switched on, which happens only after
  `site` says its page does what C006-15 asks. Until then it stores no
  text of a question, a turn or an answer, anywhere.
- The site MUST NOT send question, turn or answer text to any log,
  analytics event or error report (site BRIEF.md, "No stored text").

**C006-13. The address is not kept.** (R-027)
The service gives the visitor's address only to platform's library and
keeps it nowhere (C-009, rule C009-24).

### Example questions

**C006-14. Example questions come from a file.** (R-016)
`ask-boris` keeps the example questions the page offers as a file in its
folder, which the site reads when it builds, as it reads this repository's
other documents (D-064). They are not fetched from the service, so showing
them wakes nothing. The file is `ask-boris/sources/example-questions.yaml`.
It holds one key, `questions`: a list of 3 to 6 questions, each a string
of at most 500 characters, in the order the page may show them.

### What the page says

**C006-15. The page says what is kept.** (R-048)
Before a visitor's first question, the page MUST say:
- that questions and answers are kept for 14 days so that the owner can
  check the answers, and may be read with an AI assistant's help;
- that no address is kept;
- not to include personal details;
- how to ask for one to be deleted, through the contact page.

`ask-boris` switches the log on only after `site` says its page does this.

## Conformance

`ask-boris`'s checks are tests in its `tests/` folder (`test_results.py`,
`test_request.py`, `test_service.py`, `test_telemetry.py`), run by its
test command on every change. Each names the requirement it proves.
"Nothing stored" is checked only against the in-memory store until the
database half is built (T-05). The site's checks are its own tests, run
against the fake.

| Check | Rules | Whose |
| --- | --- | --- |
| Each of the seven results has the status and the fields of C006-8 and C006-9 | C006-8, C006-9 | ask-boris |
| A request over a limit of C006-5, or with an unknown field, is `invalid_request` and reaches no model | C006-5 | ask-boris |
| Every response of both requests, whatever its status, and the answer to the browser's preliminary request, lets the site's origin read it; a browser request from any other origin cannot read the answer; a question from such an origin, with no origin, or not declared as JSON is `invalid_request` and reaches no model | C006-2 | ask-boris |
| The ready check reaches no model, changes no count and opens no database connection; a question sent while the index lacks the service's version is `unavailable` | C006-4 | ask-boris |
| A marker phrase sent as a question and as a turn is found in nothing the service stored or sent to telemetry while the log is off; with it on, the question's phrase is only in the log and the turn's only as far as the logged rewrite repeats it | C006-12 | ask-boris |
| A log entry holds exactly the fields of C006-12, never the address or a hash of it, is gone within 14 days, also when no question comes, and can be deleted on request | C006-12 | ask-boris |
| The page shows each of the seven results, and "cannot be reached", as what it is, built against a fake service that returns each | C006-8, C006-9 | site |
| The page keeps no turn after a reload and sends no text to analytics | C006-6, C006-12 | site |
| The page sends nothing on a timer and does not resend on its own | C006-4, C006-11 | site |
| Before the first question, the page says what C006-15 asks | C006-15 | site |

The fake the site builds against is `python -m ask_boris.fake_service`
(R-046). It needs only Python's standard library. `--list` prints which
question brings which result, `--origin` names the page origin it lets
read its answers, and `--ready-delay` and `--question-delay` make it wait
before answering.

## Versioning

- The contract version is `major.minor`, at the top of this file. The
  contract became Active at version 0.5 on 2026-12-06 (D-069) and became
  `1.0` on 2026-12-09, with the service's first production deploy
  (R-039). The path's `/v1` follows the major number.
- Below `1.0`, every change raises the minor number, even one a
  conforming page would fail after.
- From `1.0`, a change a conforming page would fail after raises the
  major number: a removed or renamed field or result, a new result, a new
  required field in the request, a smaller limit, a changed status. A
  change every conforming page still meets raises the minor number: a new
  optional field, a clarification.
- Every change, below `1.0` or after, needs the agreement of `ask-boris`
  and `site` and the owner's approval (../../shared/CONTRACTS.md, "A
  contract change").
- The page MUST ignore fields of a result that it does not know.
- The sizes of C006-5 change only with ../SPEC.md.

## Open points

| Point | Question |
| --- | --- |
| Whether the owner's domain is put in front of the service's Railway address | ask-boris OQ-032 |
| The header from which the service reads the visitor's address, for a visitor on IPv6 | ask-boris OQ-020 |

## Sources

- ../../shared/CONTRACTS.md, the note on C-006.
- ../../shared/DECISIONS.md: D-047, D-049, D-059, D-064.
- `platform/contracts/c-009-model-access.md`, version 0.3: rules C009-14,
  C009-19, C009-20, C009-22 to C009-24.
- ../SPEC.md and ../OPEN_QUESTIONS.md of this project.

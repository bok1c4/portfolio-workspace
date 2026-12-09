# Brief: ask-boris

- Status: Approved 2026-12-04
- Last updated: 2026-12-09
- Amended: 2026-12-04, the last entry under "Open questions" now states the
  owner's answer to OQ-028, given in chat after the approval
- Amended: 2026-12-09, with spec amendment S-70, approved by the owner in
  chat ("Approve both"): a short question log in production. It changes
  "Out of scope", "Constraints" and "Cross-project decisions"

Written by the `ask-boris` project session on 2026-12-04 from the decisions in
../shared/DECISIONS.md and from the owner's answers in chat that day, which
are recorded in OPEN_QUESTIONS.md (OQ-003, OQ-010 to OQ-016). It says why the
project exists and within what limits. What it must do, point by point,
belongs to SPEC.md, which is not started. Approved by the owner in chat on
2026-12-04; the approval covers the goals, the non-goals and the order of
delivery.

## Purpose

`ask-boris` lets a visitor to the owner's portfolio site ask a question about
the owner's work in plain language and get a short answer that is taken only
from material the owner has supplied, with a citation the visitor can open
for every claim.

It exists for two reasons. A visitor finds out in a minute what would
otherwise take an hour of reading briefs, specs and decision records. And it
is itself a piece of the portfolio: a retrieval agent that runs live on free
models, is measured by a published eval set, and says so when it does not
know. With `site` and `evals` it forms the part of the portfolio that must be
presentable if work stops early (D-023).

## Who asks, and what a good answer is

Two kinds of visitor (owner, OQ-010):

- People on the hiring side, checking whether the owner fits an AI engineer
  or forward deployed engineer role.
- Engineers who want to see how the projects were built and why.

A good answer, for both:

- **Grounded.** Everything it states comes from the supplied material, not
  from what the model happens to know.
- **Cited.** Each claim names its source, and the visitor can open that
  source and check it.
- **Honest about gaps.** When the material does not cover the question, it
  says it does not know. It does not guess, and it does not fill a gap with
  something plausible.
- **In scope.** A question that is not about the owner's work is declined in
  one sentence, with a pointer to what it can answer (owner, OQ-012).
- **Short and plain.** A direct answer first, in English, at the level of
  the question: career level for a recruiter, design level for an engineer.

## Source material

The owner supplies and approves all of it (owner, OQ-003, OQ-014). Nothing
enters the material automatically, and nothing from a client or employer is
used.

| Source | What it is |
| --- | --- |
| This repository's documents | The public briefs, specs, designs, decision records, changelogs and published eval results of the seven projects |
| The site's pages | What is published on the portfolio site (D-039) |
| A profile | A text the owner writes for this purpose: skills, roles held, what the owner is looking for. It holds only what the owner chooses to state publicly |
| Other public repositories | READMEs and documentation of the owner's other public repositories, only those on a list the owner approves and keeps in this folder |

Personal and hiring questions (availability, location, pay, how to make
contact) are answered only from what the profile states. Otherwise the
answer is that it does not know, with a pointer to the site's contact page
(owner, OQ-015).

The profile and the list of repositories do not exist yet, and the form in
which each source is handed over is open (OQ-017).

## Goals

- **G-1 Answers about the owner's work.** A visitor asks a question in
  English on the site and receives an answer drawn from the source material
  above.
- **G-2 Citations.** Every answer shows where each claim comes from, as
  sources the visitor can open.
- **G-3 Knows its limits.** It says it does not know when the material does
  not cover a question, and declines a question that is not about the
  owner's work.
- **G-4 Follow-up questions.** Within one visit, a visitor can ask a
  follow-up that builds on the previous answer. The conversation lives only
  in the visitor's browser and is gone on reload (owner, OQ-013).
- **G-5 Measured.** It ships with its own eval set, kept in this folder
  (D-038), covering at least correct answers, citations that support the
  answer, questions it must say it does not know, and questions it must
  decline. The set is run by the shared harness (D-010, C-005), and a result
  under the threshold blocks the deploy (D-033).
- **G-6 Published as measured.** Every eval result is published on the site
  with its history, good or bad. The live version is always the last one
  that passed (owner, OQ-016).
- **G-7 Live and observable.** It runs on the internet behind the site's
  "Ask" page (owner, OQ-011), within the limits every public demo shares,
  and reports what it does through the shared telemetry (C-002). Its own
  operating numbers are published; which ones is open (OQ-027).
- **G-8 Explained.** Its documents let another engineer follow what was
  decided and why, including what was tried and did not work.

## Non-goals

- A general assistant. It gives no coding help, opinions or small talk, and
  does not answer from the model's general knowledge or from the web.
- Languages other than English, in this version (owner, OQ-012).
- The page the chat appears on, its layout and its wording. `site` owns them
  (D-017); this project serves the answers.
- The eval runner and the result format. `evals` owns them (D-038).
- The choice of model, the gateway, the limits and their counting.
  `platform` owns them (C-009).
- Accounts or sign-in for visitors.
- Keeping conversations, or any history across visits. Questions and
  answers are kept only in the short question log the owner reads to check
  answers. It is never tied to a visitor, and it is not analysed beyond
  that check (D-049, as amended; SPEC.md R-048).
- Acting on a visitor's behalf: no sending of messages, no scheduling, no
  contact form.
- Guessing personal facts, or stating pay unless the profile states it.
- Picking up source material automatically, for example every public
  repository on the owner's account.
- Client or employer code, data, schemas or internal detail, as source
  material or anywhere else.
- Images, files or voice as input.
- Training or fine-tuning a model, and local models (D-027).

## Constraints

From shared decisions:

- **Free models only, through platform's library.** Every model call goes
  through platform's Python client library and nowhere else (D-003, D-025,
  D-026, D-053, C-009). No call may cost money and no provider may train on
  what is sent (D-042, D-043, D-052). The project names no model in
  production; the library picks one from the request's label (D-050).
- **Embeddings.** `bge-m3`, through the same library. Changing it means
  rebuilding the whole index (D-028).
- **Visitor limits.** A visitor has 10 questions a day, shared with every
  other demo on the site, and one question may cause at most 6 counted model
  calls. All visitors together are held to production's share of each day's
  free allowance (D-047, D-048). A follow-up is a question. What the visitor
  is told when a limit is reached or no model has capacity is this project's
  to word.
- **Little stored text in production.** Question and answer text is stored
  only in the question log: for 14 days, read only by the owner, and only
  while the site's page tells visitors so. It is never in a log or
  telemetry. The visitor's address is never logged or kept by this project
  (D-047, D-049).
- **Hosting.** The backend runs on Railway, sleeps when idle, keeps nothing
  on its own disk, and has a stated memory budget that is measured and
  published (D-002, D-041). A first question after a quiet period is
  therefore slower; how slow is not yet measured (OQ-023).
- **Database.** The index lives in Postgres with vector search on Supabase,
  in projects `platform` owns, one for development and one for production
  (D-002, D-054). They are not provided yet (OQ-019).
- **Budget.** The project adds no cost: everything it uses is free or inside
  the Railway plan's included credit (D-020, D-044).
- **Language.** Python, because the model library exists only in Python
  (D-053). D-001 covers services outside the AI layer, and this project
  plans none.
- **Site.** The site is a separate project in its own repository on Vercel
  (D-017, D-037). The only link between the two is contract C-006.
- **Only production is deployed.** Development is the owner's machine and CI
  (D-045). Eval runs count as development and draw on its share (D-048).
- **Evals.** The eval set and its published result are part of the project,
  not an addition to it (root CLAUDE.md, rule 5).
- **Contracts first.** C-001, C-002, C-005, C-006 and C-009 are all still
  Proposed. Nothing is built against one until it is Active (rule 2).
- **Clean room.** No client or employer code, data or schemas (rule 6).
- **Gates.** This brief, then the spec, then the design, then code; only the
  owner approves a gate (D-019, D-008).
- **Licence.** MIT (D-040), in a public repository (D-057), so nothing that
  must stay private is ever written here.

## What it depends on

| From | What | State on 2026-12-04 |
| --- | --- | --- |
| `platform` | Model calls and embeddings (C-009) | Library built; live in development only; contract Proposed |
| `platform` | The visitor's address, read from a header the host sets (C-009) | Not confirmed for either host (OQ-020) |
| `platform` | Telemetry helpers (C-002) | Built; contract Proposed |
| `platform` | Deploy path and its gate (C-001) | Built in part; contract Proposed; no service deployed yet |
| `platform` | Postgres with vector search, development and production (D-054) | Not provided; no contract exists (OQ-019, P-002) |
| `evals` | A runner for this project's eval set, a pass or fail for the gate, and a result the site can publish (C-005) | Brief being written; contract not defined (OQ-021) |
| `site` | The "Ask" page, and the page that shows the eval results | Brief not approved |
| `site` and this project | How a question travels from the page to the backend and the answer back (C-006), which this project provides | Not defined (OQ-018, P-001) |
| The owner | The profile, the list of other repositories, and approval of all source material | Not yet supplied (OQ-017) |

## Order of delivery

1. **Measured in development.** The source material is indexed, questions
   are answered with citations, and the eval set runs and produces a result.
   Needs the development database and C-005.
2. **Live on the site.** The backend is deployed, the "Ask" page reaches it
   through C-006, limits apply, and results and operating numbers are
   published. Needs the production database, the visitor's address, C-001
   Active and the site's page.

The target date is open for the whole portfolio (SQ-011).

## Open questions

See OPEN_QUESTIONS.md. The ones this brief depends on:

- OQ-017: what form the source material is handed over in, and where the
  profile and the repository list are kept.
- OQ-018: how the chat page reaches the backend (C-006).
- OQ-019: the database `platform` is to provide.
- OQ-020: the visitor's address.
- OQ-021: what `evals` provides, and who sets the pass threshold.
- OQ-028, answered by the owner on 2026-12-04: material the owner has
  already published may be sent in development and eval runs. D-049 still
  says "synthetic only" until the coordinating session amends it (P-004).

## Cross-project decisions that bind this project

Full text in ../shared/DECISIONS.md; interfaces in ../shared/CONTRACTS.md
(all currently Proposed).

- The site is its own project; this project provides question answering to
  it through a contract (D-017, D-037, C-006).
- Evals run through the shared harness; the eval set stays in this folder
  (D-010, D-038, C-005).
- Built second, together with `evals`, after a minimal `platform` (D-022),
  and part of the presentable set (D-023).
- Free models behind platform's library, by label, with the per-visitor and
  daily limits (D-003, D-025 to D-028, D-042, D-043, D-047, D-048, D-050,
  D-052, D-053).
- No prompt or answer text stored in production, except the question log
  (D-049, as amended).
- Hosting on Railway under its rules, with the database on Supabase owned by
  `platform` (D-002, D-041, D-054), within the budget (D-020, D-044).

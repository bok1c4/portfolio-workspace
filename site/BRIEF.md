# Brief: site

- Status: Approved 2026-12-04
- Last updated: 2026-12-04

Rewritten by the `site` project session on 2026-12-04 from the decisions in
../shared/DECISIONS.md, from the approved briefs of `platform`, `ask-boris`
and `evals`, from a read of the live site and its public repository, and
from the owner's answers in chat that day, which are recorded in
OPEN_QUESTIONS.md (OQ-009 to OQ-015). Points marked "owner" were given by the
owner in chat on 2026-12-04. It says why the project exists and within what
limits. What the site must do, point by point, belongs to SPEC.md, which is
not started. Approved by the owner in chat on 2026-12-04; the approval covers
the goals, the non-goals and the order of delivery.

## Purpose

The portfolio is seven projects in one repository. A reader who wants to
judge them would have to find the repository, read briefs, specs and decision
records, and take the claim "measured, not just demonstrated" on trust.

`site` is the one public place where that work can be seen and checked
(D-017). For every project it shows what the project is, where it stands, a
demo that can be tried, the eval results as they were measured, and the
architecture and the decisions behind it. It is also where a visitor asks
`ask-boris` a question.

A portfolio is already live at bok1c4.com (D-039). This project extends that
site; it does not replace it (owner, OQ-010).

With `ask-boris` and `evals` it forms the part of the portfolio that must be
presentable if work stops early (D-023).

## Who visits, and what they should come away with

The same two kinds of visitor `ask-boris` names (ask-boris BRIEF.md, "Who
asks"):

- **People on the hiring side**, checking whether the owner fits an AI
  engineer or forward deployed engineer role. In a few minutes they should
  know what the owner builds, that it runs live, that its quality is measured
  and published, and how to make contact.
- **Engineers** who want to see how the projects were built and why. They
  should be able to go from a claim on a page to the evidence for it: the
  eval result behind a number, the decision record behind a choice, the
  source in the repository.

Both should leave with the same impression, and it must be a true one: every
page says what exists today, including what is unfinished, failed or
offline.

## What exists today

Read on 2026-12-04 from bok1c4.com and from the repository the owner
confirmed, `bok1c4/prtf` (owner, OQ-009). Nothing was changed there.

- A public repository, deployed by Vercel, built with Next.js 15, React 19,
  TypeScript and Tailwind 4.
- A home page with sections for an introduction, earlier projects,
  experience, skills, a description of how the owner works with AI, a home
  lab and contact, and a separate resume page with a CV to download. Its look
  is a terminal, with keyboard shortcuts and a small command prompt.
- The content is kept as data files in that repository.
- It presents the owner for backend, full-stack and DevOps roles. None of
  the seven projects of this workspace appears on it.
- Every page is built ahead of time. The site has no server-side route of
  its own.
- It has no tests, no CI definition and no licence file, and it loads
  Vercel's visitor analytics.

How it is deployed today (from Git automatically, or otherwise) was not
read, because that is a Vercel setting (OQ-018).

## What the site shows for a project

Each of the seven projects has a page from the start (owner, OQ-011). A
project's page has up to four parts, and a part appears only when what it
shows exists:

| Part | What it is | When there is nothing to show yet |
| --- | --- | --- |
| Status | What the project is for, and the phase it is in: brief, spec, design, build or live | Always shown. A project that is not built says so |
| Architecture and decisions | How the project is built and why, made from this repository's own documents (owner, OQ-012) | Shows the documents that exist; a project with only a brief shows the brief |
| Eval results | The project's results as measured, with their history (D-060) | Left out until the project has a first result. `platform` has no AI feature and shows its published numbers instead (D-018) |
| Demo | A way to try the project | Left out until the project is live |

A demo that exists but cannot be reached at the moment is shown as offline,
with a recorded demo in its place, never as an error and never as if it
were working (D-036). This matters most for the projects that will run on
the owner's home server (D-002, D-024).

The system-level picture, how the seven projects fit together, has a page of
its own, made from ../shared/ARCHITECTURE.md and ../shared/DECISIONS.md.

## Goals

- **G-1 One front door.** Everything public about the portfolio is reachable
  from bok1c4.com: every project, its demo, its eval results and its
  architecture and decisions (D-017, D-039).
- **G-2 Leads with the AI work.** A visitor who lands on the home page sees
  the AI portfolio and the way to the "Ask" page first. What the site
  carries today (experience, skills, earlier projects, CV, contact) stays
  (owner, OQ-010, OQ-013). The wording is the owner's to approve.
  Withdrawn 2026-12-22 (SPEC.md, S-20): the home page leads with the
  owner's consulting work and links, in English and Serbian.
- **G-3 A page for every project, with its true status.** All seven projects
  have a page from the first slice on, each showing the phase it is really
  in. A part that does not exist yet is left out, not faked (owner, OQ-011).
- **G-4 Architecture and decisions from the source.** Each project's
  architecture and decisions page, and the page for the whole system, are
  made from this repository's documents when the site builds, so the site
  never says something the repository does not (owner, OQ-012).
- **G-5 Eval results as measured.** Every project with an AI feature has an
  eval page showing each result from a run on `main`, good or bad, with its
  history, so a reader can see the trend. A run that did not finish is
  listed with its reason and no score. The page shows what `evals` puts in a
  result for the reader to judge it, including the judge's measured
  agreement where a model judged (D-060, D-062, C-010).
- **G-6 The "Ask" page.** A visitor asks `ask-boris` a question on its own
  page of the site, reached from the navigation and the home page. The page
  offers example questions, states the daily limit, and links to the eval
  results. It is in English. The conversation of a visit is kept only in
  the visitor's browser and is gone on reload (D-059, C-006).
  Withdrawn 2026-12-22 (SPEC.md, S-20): the site has no "Ask" page.
- **G-7 Honest when something is not available.** A demo that is offline,
  asleep, out of capacity or over a visitor's limit is shown as exactly
  that, each in plain words, and an offline demo has a recorded demo in its
  place (D-036, D-047). The site itself stays up when the home server is
  not (D-002).
- **G-8 From claim to evidence.** From any number, result or stated decision
  on the site, a visitor can open what stands behind it: the result, the
  decision record or the source document. Citations in an `ask-boris`
  answer can be opened the same way (ask-boris BRIEF.md G-2); this
  sentence is withdrawn with G-6 (S-20).
- **G-9 Gated and measured itself.** The site has no AI feature of its own,
  so it has no eval set. Its deploy is blocked by a failed or missing test
  run (D-033, SQ-017), and it publishes its own uptime and a measured
  page-speed and accessibility score (owner, OQ-015; D-032).
- **G-10 Followable.** Its brief, spec, design and decision records let
  another engineer follow what was decided and why.

## Non-goals

- A rebuild or redesign of the existing site. The new pages are added to it
  and keep its look (owner, OQ-010). Withdrawn 2026-12-22 (SPEC.md,
  S-20): the owner had the site rebuilt.
- Producing answers. `ask-boris` answers; the site shows the page, the
  question box and what comes back (D-017, C-006).
- Producing, scoring or altering eval results. `evals` produces them; the
  site shows them as they are and never filters, rounds up or hides one
  (D-038, D-060).
- Writing a second account of the architecture or the decisions. The
  repository's documents are the source (owner, OQ-012).
- The agents and services behind the demos, their limits and the counting
  of those limits. They belong to their projects and to `platform` (C-009).
- Hosting, the deploy mechanism in this repository, telemetry and the
  health signal for the home server. `platform` owns them; the site
  consumes them.
- Accounts or sign-in for visitors.
- Storing a visitor's questions, answers or conversation on any server
  (D-049), and keeping a conversation across reloads or visits (D-059).
- Languages other than English on the "Ask" page (D-059).
- A contact form, a blog, comments or a newsletter. Contact stays as it is
  today.
- A content management system. Content comes from files.
- Any paid service (D-044).
- Client or employer code, data or schemas, on any page (root rule 6).

## Constraints

From shared decisions:

- **Where the code lives.** In the existing public repository
  `bok1c4/prtf`, which Vercel deploys. `site/` in this workspace holds only
  the brief, the spec, the design and decision records (D-037; owner,
  OQ-009). Tests live with the code and name the requirement of
  `site/SPEC.md` they prove (root rule 4).
- **Hosting.** Vercel, on stage 1 hosting for good, so the site is up when
  the home server is not (D-002). Vercel's free plan is for personal,
  non-commercial use and allows 100 deployments a day and a limited amount
  of function time a month (SQ-007); the site must fit inside it.
- **Budget.** The whole budget is the Railway plan's fee. The site must
  cost exactly 0 (D-020, D-044).
- **Domain.** bok1c4.com (D-039). Moving its DNS is a separate step the
  owner confirms (D-035) and is not part of this project.
- **Deploy gate.** A failed or missing test run blocks the site's deploy.
  The gate is written in the site's own repository by this project's
  session (D-033, SQ-017; platform SPEC.md, note to R-003). D-033 has
  Vercel deploy from the workflow, with automatic deploys from Git turned
  off.
- **Eval results.** Published results are files in this repository, kept
  apart from `main`'s code, and the site reads them when it builds. Their
  format is contract C-010, which `evals` provides (D-060). How the site's
  build learns of a new result is open (SQ-019).
- **Published as measured.** Every result from a run on `main` is shown,
  with its history. The live version of a feature is the last one that
  passed (D-060).
- **The "Ask" page.** As D-059 describes it; the link to `ask-boris` is
  contract C-006 and nothing else (ask-boris BRIEF.md, "Constraints").
- **Visitor limits.** 10 questions a day per visitor, shared across every
  demo on the site; a follow-up counts as a question (D-047, D-059). The
  limit is enforced behind the demos by platform's library, not by the
  site; the site states it.
- **No stored text.** Production stores no prompt or answer text anywhere
  (D-049). The site adds no log, analytics event or error report that would
  carry a question or an answer.
- **Offline demos.** The site checks a health address and shows an offline
  demo with a recorded demo in its place (D-036). The health signal is a
  later goal of `platform` (platform BRIEF.md G-11).
- **Contracts first.** The site consumes C-001, C-002, C-006 and C-010. All
  four are Proposed. Nothing is built against one until it is Active (root
  rule 2).
- **Licence.** Code made public is MIT (D-040). The site's repository has no
  licence file today (OQ-025).
- **Public repositories.** Both this repository and the site's are public
  (D-037, D-057), so nothing that must stay private is written in either.
- **Clean room.** No client or employer code, data or schemas; demo data is
  synthetic (root rule 6).
- **Gates.** This brief, then the spec, then the design, then code; only the
  owner approves a gate (D-008, D-019). At most two projects are in build at
  once (D-022).

From the site as it is:

- **Extend, not replace.** The existing pages, their content and their
  addresses keep working (owner, OQ-010).
- **Built ahead of time where possible.** Project, architecture and eval
  pages are made when the site builds, from files, so they need no running
  service and are up whenever the site is. Only the "Ask" page and the
  check whether a demo is reachable depend on something live.

## What it depends on

| From | What | State on 2026-12-04 |
| --- | --- | --- |
| `evals` | The result format and the place published results are read from (C-010) | Brief approved; contract Proposed, not defined |
| `evals`, `platform` | A result file written by each run on `main`, and a way for the site's build to learn of a new one (SQ-019) | Open (OQ-017) |
| `ask-boris` | Question answering: a question with the earlier turns in, an answer with citations or one of the distinct refusals out (C-006) | Brief approved; contract Proposed, not defined; who calls whom is open (OQ-016) |
| `ask-boris` | A live backend behind the "Ask" page | Not built |
| `platform` | The rule the site's own gate must meet (C-001, note to R-003) | Stated; the site has no gate yet (OQ-018) |
| `platform` | Telemetry for anything the site runs on a server (C-002) | Contract Proposed; whether it applies to the site is open (OQ-026) |
| `platform` | Its published numbers: load tests, uptime, cost (platform BRIEF.md G-6) | Later slice of `platform`; no contract (OQ-022) |
| `platform` | The signal that the home server is reachable (platform BRIEF.md G-11, D-036) | Later slice of `platform`; no contract (OQ-021) |
| Every project | Its documents in this repository, and a status the site can read | Exist; no rule yet on which are shown or how the phase is read (OQ-019, OQ-020) |
| Every project with a demo | A recorded demo for when it is offline (D-036) | None exists (OQ-021) |
| The owner | The home page's wording, and approval of what is shown | Not yet written (OQ-028) |

What others depend on from the site:

- `ask-boris` uses the site's pages as source material and may cite them
  (ask-boris BRIEF.md, "Source material"), so page addresses must stay
  stable (OQ-019).
- `evals` counts its eval pages on the site as its "live" (D-063).

## Order of delivery

Given by the owner (OQ-014). Each slice goes public when it is ready.

1. **Project pages.** G-1 to G-4 and G-10, and the gate and own numbers of
   G-9: a page for each of the seven projects with its true status and its
   architecture and decisions, the system page, and the home page leading
   with the AI work. Needs nothing from another project except the
   documents already in this repository.
2. **Eval pages.** G-5 and the evidence links of G-8. Needs C-010 Active
   and the first result file (`evals` slice 3).
3. **The "Ask" page.** G-6, and G-7 for `ask-boris`. Needs C-006 Active and
   `ask-boris` live (`ask-boris` slice 2). With this slice the presentable
   portfolio of D-023 is complete on the site's side.
4. **The later projects.** Demos of `odoo-copilot`, `doc-intake` and
   `incident-agent` as each goes live, the offline state with recorded
   demos (D-036), and platform's published numbers.

The target date is open for the whole portfolio (SQ-011).

## Open questions

See OPEN_QUESTIONS.md. The ones this brief depends on:

- OQ-016: whether the browser or the site's server calls `ask-boris`
  (C-006), which also decides how the visitor's address reaches it unforged.
- OQ-017: how the site's build reads result files and learns of a new one
  (SQ-019).
- OQ-018: the site's deploy gate in its own repository (SQ-017).
- OQ-019, OQ-020: which documents the architecture and decisions pages
  show, and how a project's phase is read.
- OQ-021: offline demos and their recordings.
- OQ-022: how platform's and the projects' published numbers reach the
  site.

Answered by the owner in chat on 2026-12-04 and taken in above: OQ-009 to
OQ-015.

## Cross-project decisions that bind this project

Full text in ../shared/DECISIONS.md; interfaces in ../shared/CONTRACTS.md
(all currently Proposed).

- Its own project and the single public entry point; it publishes every
  project's eval page (D-017).
- Its code lives in the existing public repository that Vercel deploys;
  this folder holds its brief, spec and design (D-037). Domain bok1c4.com
  (D-039).
- Stays on stage 1 hosting; shows a demo as offline with a recorded demo in
  its place (D-002, D-036).
- Budget 0 to 5 USD a month, all of it Railway's (D-020, D-044).
- CI is GitHub Actions and a failed run blocks the deploy (D-033); its own
  gate is written in its own repository (SQ-017).
- The chat is on its own "Ask" page (D-059); question answering comes from
  `ask-boris` through C-006.
- Eval results are published as measured with their history, as files in
  this repository that the site reads when it builds (D-060, C-010); a
  judge's agreement is published next to what it judged (D-062).
- 10 questions a day per visitor across every demo (D-047); no prompt or
  answer text stored in production (D-049).
- UptimeRobot watches the site (D-032).
- Part of the presentable portfolio with `ask-boris` and `evals` (D-023).
- MIT for public code (D-040).

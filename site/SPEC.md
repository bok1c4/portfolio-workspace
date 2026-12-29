# Spec: site

- Status: Approved 2026-12-06
- Brief: approved 2026-12-04
- Last updated: 2026-12-22
- Amended: 2026-12-06, amendment S-1, approved by the owner in chat: the
  site agrees to C-006 version 0.6 and reads it at that version. Changed:
  the row of C-006 under "Interfaces", "The site's agreement to C-006"
  and the list under "Open questions". No requirement changed
- Amended: 2026-12-07, amendment S-2, approved by the owner in chat: every
  project listed with its architecture; the hero first; the CV one page;
  checkable tone rules. Changes R-001 to R-004, R-008, R-016 to R-018,
  R-025; adds R-070 to R-079. Full text in docs/spec-amendments.md
- Amended: 2026-12-07, amendment S-3, approved by the owner in chat:
  R-073, the Tokos page's text and diagram are the owner's approved text
- Amended: 2026-12-07, amendment S-4, approved by the owner in chat: every
  project in the home page's Work section, grouped by category; replaces
  "Selected work" (R-003), and changes R-002 and R-078 rules 1 and 2
- Amended: 2026-12-07, amendment S-5, approved by the owner in chat:
  aimed at systems and networking roles; a new role line (R-002, R-079),
  systems projects first on the CV (R-079) and in Work (S-4), and the
  C and C++ repositories as cards before they are pinned (R-070)
- Amended: 2026-12-08, amendment S-6, approved by the owner in chat:
  R-080, a diagram opens full-window, to zoom and drag
- Amended: 2026-12-08, amendment S-7, approved by the owner in chat:
  R-081, a project's disclosures beside its eval results
- Amended: 2026-12-08, amendment S-8, approved by the owner in chat:
  R-077's first part also holds the link to a project's eval results
- Amended: 2026-12-08, amendment S-9, approved by the owner in chat:
  R-030, a run that did not finish shows no score, and its own reason as
  written
- Amended: 2026-12-09, amendment S-10, approved by the owner in chat:
  R-071 and R-077, an other repository's page shows R-077's parts with
  its README whole on a page of its own, and its purpose from the README
- Amended: 2026-12-09, amendment S-11, approved by the owner in chat:
  R-070, S-4 and R-077, pages for the e-commerce platform, SnapSyncAi and
  Insightify once pinned, and Insightify one project of three repositories
- Amended: 2026-12-09, amendment S-12, approved by the owner in chat:
  R-050 shows the seconds waited and why, and R-082, a question sent while
  the service wakes is held and sent once
- Amended: 2026-12-09, amendment S-13, approved by the owner in chat:
  R-077's first part also holds the link to a project's demo on the site
- Amended: 2026-12-09, amendment S-14, approved by the owner in chat:
  the site reads C-006 at version 1.0; its last open point, waiting
  times, is settled
- Amended: 2026-12-09, amendment S-15, approved by the owner in chat:
  the hero says an agent answers questions about the owner's work, with a
  link to `/ask`, and ask-boris's card links to `/ask` (R-002, R-078 rule 2)
- Amended: 2026-12-09, amendment S-16, approved by the owner in chat:
  the site reads C-006 at version 1.1; `/privacy`, the "Ask" page and the
  hero's line say what ask-boris's question log keeps (R-022, R-043)
- Amended: 2026-12-09, amendment S-17, approved by the owner in chat:
  five CVs, the AI and forward deployed one at `/resume`, each one A4 page
  and offered as a PDF; the hero follows it (R-079, R-002, R-018)
- Amended: 2026-12-09, amendment S-18, approved by the owner in chat:
  the CVs list the workspace's projects by name, not the workspace, and
  have no counts line (R-079)
- Amended: 2026-12-09, amendment S-19, approved by the owner in chat:
  the CVs name odoo-copilot (in build) and what comes next, the hosting
  providers used, and no cross-shop (R-079)
- Amended: 2026-12-22, amendment S-20, approved by the owner in chat: a
  consulting site in English and Serbian with a blog; the "Ask" page is
  withdrawn (R-042 to R-058, R-065, R-082). Changes R-001 to R-003,
  R-016 to R-020, R-022, R-062, R-067, R-070 and R-077 to R-079; adds
  R-083 to R-085
- Amended: 2026-12-22, amendment S-21, approved by the owner in chat: the
  system page becomes a blog article, and another says why `ask-boris` was
  retired.
- Amended: 2026-12-23, amendment S-22, approved by the owner in chat: the
  blog and the projects list no longer name `ask-boris` (R-070, R-084).
- Amended: 2026-12-24, amendment S-23, approved by the owner in chat: a
  font for running text, system diagrams in the blog, page descriptions
  and motion. Changes R-078 and R-084; adds R-086 and R-087.
- Amended: 2026-12-29, amendment S-24, approved by the owner in chat: a
  diagram in an article may draw a real system of the owner's and then
  says so (R-084).
- Amended: 2026-12-29, amendment S-25, approved by the owner in chat: the
  knowledge notes diagram is a drawing of a real system; R-084's
  acceptance holds for every diagram recorded as one.

Drafted by the `site` project session on 2026-12-06 from BRIEF.md, from
../shared/DECISIONS.md and ../shared/CONTRACTS.md as they stand on that day,
from the contracts C-006 (version 0.5) and C-010 (format version 1), and
from the owner's answers in chat that day (OPEN_QUESTIONS.md, OQ-019,
OQ-021, OQ-023 to OQ-025, OQ-031).

This spec says what the site must do, never how. A technology is named only
where a decision or a contract fixes it, and that decision is cited.

How to read it:

- "The site" means the public site at bok1c4.com (D-039), whose code is in
  `bok1c4/prtf` (D-037). "The workspace" means the repository
  `bok1c4/portfolio-workspace`.
- A value marked "starting value" is proposed here and is approved with
  this spec. It changes only by a spec change.
- A point marked "proposed here" is not covered by an earlier decision and
  is approved with this spec. They are listed at the end.
- **Approving this spec makes C-006 and C-010 Active** (D-069), because it
  is the consumer's spec both wait for. The points of each that the site
  does not agree to as written are listed under "Interfaces" and stay open
  after that, as D-069 allows.
- Changed on 2026-12-06 after the coordinating session's review of the
  first draft: C-006 is read at version 0.5, R-056 no longer tests a "not
  ready" answer the contract has dropped, and R-031 no longer calls a
  passed run live. Changed again the same day after the `evals` session's
  read as provider of C-010: R-029, R-031, R-032, R-040, R-041 and R-063
  are made more exact and R-069 is added. A last pass against C-010 as
  merged that day: three points of the site's agreement are settled and
  R-029 uses the list's counts where an entry has them.

## Scope

This spec covers the first three slices of BRIEF.md, "Order of delivery":

1. **Project pages**: a page for each of the seven projects with its true
   status and its documents, the system page, the home page leading with
   the AI work, and the site's own gate and numbers (G-1 to G-4, G-9,
   G-10).
2. **Eval pages**: every project's eval results as measured, with history
   (G-5, G-8).
3. **The "Ask" page** (withdrawn by S-20): a visitor asks `ask-boris` a question (G-6, G-7 for
   `ask-boris`).

It leaves out slice 4: demos of `odoo-copilot`, `doc-intake` and
`incident-agent`, the offline state with recorded demos (D-036, C-013) and
platform's published numbers (C-012). Those get requirements by a spec
change when their contracts exist. See "Out of scope".

The site has no AI feature of its own, so it has no eval set (D-065).

## Actors

- **Visitor.** Anyone who opens the site. Two kinds matter (BRIEF.md): a
  person on the hiring side, and an engineer reading how things were built.
- **The owner.** Approves wording, merges changes, holds every key.
- **The build.** What turns the site's code, the workspace's documents and
  the published eval results into pages. It runs with nobody present.
- **The timer.** A scheduled job in the site's repository that starts a
  build when something the site shows has changed (R-020).
- **`ask-boris`.** Answers questions from the "Ask" page (C-006) and reads
  the site's pages as source material.
- **`evals`.** Writes the result files the site reads (C-010).
- **Every project session.** Writes the documents and the STATUS.md that
  the site shows (D-064).

## Glossary

- **Project.** One of the seven folders of the workspace: `platform`,
  `evals`, `site`, `ask-boris`, `odoo-copilot`, `doc-intake`,
  `incident-agent`.
- **Document.** A Markdown file of the workspace that the site shows as a
  page (R-009).
- **Built commit.** The commit of the workspace's `main` whose documents a
  build read.
- **Phase.** The value of the `Phase:` line of a project's STATUS.md, one
  of Initialized, Brief, Spec, Design, Build, Live
  (../shared/CONVENTIONS.md).
- **Results root.** The place in the workspace where published eval
  results are read (C-010, rule C010-1). Not settled (SQ-019).
- **Result, run, verdict, reason.** As in C-010.
- **Finished run.** A run whose verdict is `passed` or `failed`.
- **Service.** The deployed `ask-boris` backend (C-006).
- **Turn, visit.** As in C-006.
- **Production site.** The deployment served at `https://bok1c4.com`. Any
  other deployment of the site's code, such as a preview, is not it.
- **Existing pages.** The home page with its sections, the resume page and
  the CV file, as they were on 2026-12-04 (BRIEF.md, "What exists today").

## Functional requirements

Requirements R-001 to R-027 belong to slice 1, R-028 to R-041 and R-069 to
slice 2, R-042 to R-058 to slice 3.

### Slice 1: project pages

### R-001: Existing pages stay

- Requirement: The site shall keep serving every existing page at its
  existing address with its existing content.
- Why: BRIEF.md, "Extend, not replace" (D-064).
- Acceptance:
  - Given the addresses `/`, `/resume` and the CV file, when each is
    requested, then each answers with its page or file.
  - Given the home page, when it is read, then the sections introduction,
    earlier projects, experience, skills, AI workflow, home lab and contact
    are each present.
- Verified by: test

- **Changed by S-2 (Existing pages stay), approved 2026-12-07.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - Requirement: The site shall keep serving `/`, `/resume` and the CV file
    at their addresses, and the home page's sections hero, Selected work
    (`#work`), Experience, About and Contact.
  - Acceptance:
    - Given the three addresses, when each is requested, then each answers.
    - Given the home page, when it is read, then those sections are present
      and `#capabilities`, `#ai` and `#homelab` are not.
    - Given `/resume` and the CV file, when they are read, then they follow
      R-079.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: `/`, `/resume` and the CV files stay at their addresses; the home page's sections of S-2 and S-4 are no longer required.

### R-002: Home page leads with the AI work

- Requirement: The home page shall show, before any other section, an
  introduction to the AI portfolio that links to the projects list.
- Why: G-2 (owner, OQ-013).
- Acceptance:
  - Given the home page, when it is read from the top, then the first
    section names the AI portfolio and holds a link to `/projects`.
  - Given slice 3 is live, when the home page is read, then the same
    section also holds a link to `/ask`.
  - Given the wording of that section, when it is deployed, then it is the
    wording the owner approved (OQ-028).
- Verified by: test; the wording by the owner's review

- **Changed by S-2 (Home page leads with who the owner is), approved 2026-12-07.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - Requirement: The home page shall open with the hero, which names the
    owner, the roles he is looking for in one line of his wording,
    where and how he works, and links to the CV and the contact section;
    followed by Selected work.
  - Why: the owner's question of 2026-12-07; a recruiter decides in the
    first seconds whether the role fits, so identity and role come before
    claims about projects (replaces the AI block first of OQ-013 and
    OQ-036).
  - Acceptance:
    - Given the home page, when it is read from the top, then the first
      section is the hero with the name, the role line, location and work
      arrangement, and links to the CV and to `#contact`.
    - Given the hero's role line, when it is deployed, then it is the
      wording the owner approved (OQ-050).
    - Given slice 3 is live, when the hero is read, then it also links to
      `/ask`.

- **Changed by S-4 (approved 2026-12-07).** Where this differs, docs/spec-amendments.md, S-4, takes precedence: every project in Work, grouped by category; the home page order is the hero, Work, Experience, About, Contact.

- **Changed by S-15 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-15, takes precedence: the hero holds, before its buttons, the owner's approved line saying an agent answers questions about his work, and a link to `/ask` among its buttons; the home page sends nothing to the service.
- **Changed by S-16 (approved 2026-12-09).** The hero's line no longer ends "and nothing is kept"; docs/spec-amendments.md, S-16, gives its text.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: the home page shows the name, the role line (equal to the headline of `/resume` in the same language), a short text on consulting, integrations and custom software, links to the studio, the blog, the CV, GitHub, LinkedIn and email, then the technologies used. No hero, no line about an agent and no link to `/ask`.

### R-003: Projects list

- Requirement: The site shall have a page at `/projects` that lists all
  seven projects, each with its purpose in one sentence and its phase.
- Why: G-1, G-3.
- Acceptance:
  - Given the page, when it is read, then it lists exactly the seven
    projects of the glossary, each linking to its project page.
  - Given a project whose phase is Brief, when the list is read, then that
    project's entry says Brief.
- Verified by: test

- **Selected work, changed by S-2.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - The home page's Selected work section opens with one sentence on the
    portfolio and shows at most four project cards: ask-boris, evals,
    platform, and the owner's choice of one other project (OQ-051); each
    card as R-078 rule 2, with its true phase. Below the cards it lists
    every other project of R-070, one line each: the name, its
    one-sentence purpose, and a link to its page, or to its repository for
    a card-only project. The same list, in full, is `/projects`.
  - Acceptance:
    - Given the home page, when Selected work is read, then every project
      of R-070 appears in it exactly once: as one of the four cards or as
      one line of the list.
    - Given a line of the list, when it is read, then it holds only the
      name, one sentence and one link.

- **Changed by S-2 (Projects list), approved 2026-12-07.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - Requirement: The site shall list every project of R-070 at `/projects`
    and in the home page's Projects section, each with its one-sentence
    purpose, in the two groups of R-070; a workspace project also with its
    phase.
  - Acceptance: as before for the seven workspace projects; given an other
    project, when the list is read, then it shows the project's name, its
    purpose and a link to its page when it has one.

- **Changed by S-4 (approved 2026-12-07).** Where this differs, docs/spec-amendments.md, S-4, takes precedence: every project in Work, grouped by category; the home page order is the hero, Work, Experience, About, Contact.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: `/projects` is the one list of projects; the home page has no Work section.

### R-004: A page for every project

- Requirement: The site shall have a page for each project at
  `/projects/<project>`, whatever the project's phase.
- Why: G-3 (D-064).
- Acceptance:
  - Given each of the seven folder names, when its page is requested, then
    it answers with a page naming that project and what it is for.
  - Given a project with no spec, no code and no result, when its page is
    requested, then the page exists.
- Verified by: test

- **Changed by S-2 (A page for every project), approved 2026-12-07.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - Requirement: The site shall have a page for each workspace project and
    for each project of R-071 and R-073.

### R-005: The phase shown is the phase recorded

- Requirement: A project's page shall show the phase recorded in the
  `Phase:` line of that project's STATUS.md at the built commit.
- Why: G-3; the visitor must leave with a true impression (BRIEF.md).
- Acceptance:
  - Given a STATUS.md with `Phase: Spec`, when the site is built, then the
    project's page says Spec.
  - Given the same file changed to `Phase: Design` on `main`, when the next
    build has run, then the page says Design.
- Verified by: test

### R-006: The gate table shown

- Requirement: A project's page shall show the six rows of the gate table
  of that project's STATUS.md, with each row's state as written.
- Why: G-3, G-8: the phase alone does not say what is approved.
- Acceptance:
  - Given a gate table whose Brief row says "Approved 2026-12-04", when the
    page is read, then it shows that row with that text.
- Verified by: test

### R-007: A status that cannot be read is shown as such

- Requirement: When a project's STATUS.md does not have a `Phase:` value
  that is one of the six words, the project's page shall say that the
  status could not be read and link to the file.
- Why: The site never guesses a status. A broken file in one project must
  not take the whole site down. Proposed here.
- Acceptance:
  - Given a STATUS.md with `Phase: Almost done`, when the site is built,
    then the build succeeds, the page says the status could not be read,
    and no phase is shown.
  - Given a gate table without its six rows in order, when the site is
    built, then the page says the gate table could not be read and shows no
    table.
- Verified by: test

### R-008: A part appears only when it exists

- Requirement: A project's page shall show an eval part only when the
  project has a list of results, and a demo part only when the project has
  a demo on the site.
- Why: G-3: nothing is faked (D-064).
- Acceptance:
  - Given a project with no list of results, when its page is read, then
    it has no eval heading, no empty table and no "coming soon" text.
  - Given a project other than `ask-boris`, when its page is read in the
    slices this spec covers, then it has no demo part.
  - Given `ask-boris` once slice 3 is live, when its page is read, then its
    demo part links to `/ask`.
- Verified by: test

- **Changed by S-2 (A part appears only when it exists), approved 2026-12-07.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - Adds: Given an other project, when its page is read, then it has no
    status, eval or demo part.

### R-009: Documents as pages

- Requirement: The site shall show each of these files of the workspace as
  a page of its own: for every project, BRIEF.md, SPEC.md, STATUS.md,
  CHANGELOG.md, OPEN_QUESTIONS.md, every Markdown file under `docs/` and
  every Markdown file under `contracts/`; from `shared/`, every Markdown
  file; and the README.md at the root.
- Why: G-4 (D-064). The owner chose that nothing the repository shows is
  hidden, open questions included (OQ-019).
- Acceptance:
  - Given a project with a `docs/adr/0001-example.md`, when the site is
    built, then a page for that file exists and the project's page links to
    it.
  - Given a project whose folder has no `docs/design.md`, when its page is
    read, then no link to a design is shown.
  - Given a project's CLAUDE.md, when the site is built, then no page is
    made for it. It is a working instruction, not a document; proposed
    here.
- Verified by: test

### R-010: A document is shown as written

- Requirement: A document's page shall show the whole content of the file
  at the built commit, with nothing left out or reworded.
- Why: G-4: the site never says something the repository does not.
- Acceptance:
  - Given a document with headings, lists, tables and code blocks, when
    its page is read, then every heading, list item, table cell and code
    line of the file is present in the same order.
- Verified by: test

### R-011: The source and version of a document are shown

- Requirement: A document's page shall name the built commit and link to
  the same file on GitHub at that commit.
- Why: G-8: from a claim to its evidence.
- Acceptance:
  - Given a document's page, when it is read, then it shows the first
    seven characters of the built commit and a link whose address holds the
    full commit and the file's path.
- Verified by: test

### R-012: Diagrams are drawn

- Requirement: A Mermaid diagram in a document shall be shown as a drawn
  diagram.
- Why: Diagrams are kept as Mermaid text (../shared/CONVENTIONS.md); a
  visitor should see the picture.
- Acceptance:
  - Given a document with a Mermaid block, when its page is opened in a
    browser, then a drawing is shown in place of the block.
  - Given a Mermaid block that cannot be drawn, when the site is built,
    then the build succeeds and the page shows the block's text.
- Verified by: test

### R-013: Links between documents lead to pages of the site

- Requirement: A link in a document to another file of the workspace shall
  lead to that file's page on the site when the file is a document, and to
  the file on GitHub at the built commit when it is not.
- Why: G-8. A visitor following a reference must not land on a missing
  page.
- Acceptance:
  - Given a document that links to `../shared/DECISIONS.md`, when the link
    is followed on the site, then the decisions page opens.
  - Given a document that links to a schema file, when the link is
    followed, then the file opens on GitHub at the built commit.
- Verified by: test

### R-014: Decision and contract numbers are links

- Requirement: An ID of the form `D-NNN` or `C-NNN` in a document's text
  shall link to that entry on the page of ../shared/DECISIONS.md or
  ../shared/CONTRACTS.md.
- Why: G-8: every constraint cites a decision; a visitor should reach it in
  one step. Proposed here.
- Acceptance:
  - Given the text "(D-047)" in a document, when it is followed, then the
    decisions page opens at the row of D-047.
  - Given an ID with no entry in the register, when the site is built, then
    the ID is shown as plain text and the build succeeds.
- Verified by: test

### R-015: The system page

- Requirement: The site shall have a page at `/system` that shows how the
  seven projects fit together, made from ../shared/ARCHITECTURE.md, and
  links to the pages of the other shared documents.
- Why: BRIEF.md, "What the site shows for a project"; G-4.
- Acceptance:
  - Given `/system`, when it is read, then it shows the content of
    ARCHITECTURE.md and links to the decisions, contracts, conventions and
    shared open-questions pages.
- Verified by: test

- **Changed by S-21 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-21, takes precedence: the page at `/system` is replaced by a blog article in both languages that explains how the projects work together; `/system` and `/sr/system` lead to it.

### R-016: Navigation reaches every new page

- Requirement: The site's navigation shall link to the projects list and
  the system page from every page.
- Why: G-1.
- Acceptance:
  - Given any page of the site, when its navigation is read, then it holds
    links to `/projects` and `/system`.
  - Given slice 3 is live, when the navigation is read, then it also holds
    a link to `/ask` (D-059).
- Verified by: test

- **Changed by S-2 (Navigation reaches every new page), approved 2026-12-07.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - Adds: the top bar's tabs `skills`, `ai` and `lab` and the keyboard
    chords `g s`, `g a` and `g l` are removed; so are the shell entries of
    the removed sections (R-078). Every remaining address, tab and chord
    works as before.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: the top bar links to the blog, the CV and the same page in the other language; the footer of every page links to `/projects`, `/system` and `/privacy`.

- **Changed by S-21 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-21, takes precedence: the footer of every page links to `/projects` and `/privacy`, no longer to `/system`; `/projects` links the article of R-015.

### R-017: Addresses are fixed

- Requirement: The site shall serve its pages at these addresses:
  `/projects`, `/projects/<project>`, `/projects/<project>/docs/<path of
  the file below the project's folder, without ".md", in lower case>`,
  `/system`, `/system/docs/<name of the shared file, without ".md", in
  lower case>`, `/projects/<project>/evals`,
  `/projects/<project>/evals/<run id>`, `/ask` and `/privacy`.
- Why: `ask-boris` cites pages of the site by their address (C-006, rule
  C006-10) and other people link to them, so an address must not move.
- Acceptance:
  - Given `ask-boris/docs/adr/0003-example.md`, when the site is built,
    then its page is at `/projects/ask-boris/docs/docs/adr/0003-example`.
  - Given an address that was live in an earlier deploy and whose file
    still exists, when it is requested, then it answers with the page.
  - Given a document that was renamed in the workspace, when its old
    address is requested, then the site answers "not found" with a link to
    the project's page. Redirects for renamed files are not required;
    proposed here.
- Verified by: test

- **Changed by S-2 (Addresses are fixed), approved 2026-12-07.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - Adds: an other project's page is `/projects/<slug>`, where the slug is
    the repository's name in lower case (`message-queue`,
    `pgpkeytypedetector`); its listed documents are
    `/projects/<slug>/docs/<path, lower case, without ".md">`; the Tokos page
    is `/projects/tokos-admin-panel`. A slug never equals a workspace
    project's name; the build fails if it would.
  - The anchors `/#capabilities`, `/#ai` and `/#homelab` stop existing.
    `/` still answers.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: adds `/blog`, `/blog/<slug>`, `/blog/knowledge.json` and the Serbian addresses of R-083 under `/sr`; `/projects/portfolio-workspace` shows the projects list and `/ask` only forwards, both for old links.

- **Changed by S-21 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-21, takes precedence: `/system` and `/sr/system` only forward, to the article of R-015; `/system/docs/<name>` stays, `/system/docs/architecture` included.

### R-018: The sitemap lists every page

- Requirement: The site's sitemap shall list every page the build made.
- Why: `ask-boris` and search engines find the pages through it.
- Acceptance:
  - Given a build, when the sitemap is read, then every address of R-017
    that the build made is in it, and no address that answers "not found".
- Verified by: test

- **Changed by S-2 (The sitemap lists every page), approved 2026-12-07.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - Adds the pages of R-071 and R-073.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: every page the build made, `ask-boris`'s included, but not `/ask`, `/projects/portfolio-workspace` or the data file.

- **Changed by S-21 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-21, takes precedence: `/system` and `/sr/system` are not in the sitemap.

### R-019: Pages can be read without scripts

- Requirement: Every project page, document page, eval page and the system
  page shall show its full text in a browser with scripts turned off.
- Why: These pages are built ahead of time (BRIEF.md); a reader program
  such as the one `ask-boris` uses, and a visitor behind a strict browser,
  must get the content.
- Acceptance:
  - Given a document page fetched without running scripts, when its text is
    read, then the whole document is in it, a Mermaid block as its text.
  - Given the "Ask" page with scripts off, when it is read, then it says
    that asking needs scripts, and still shows the limit and the link to
    the eval results.
- Verified by: test

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: the criterion about the "Ask" page is withdrawn; the blog's articles are among the pages read without scripts (R-084).

### R-020: The site follows the workspace within six hours

- Requirement: When a document, a STATUS.md, the example questions file or
  a published result changes in the workspace, the production site shall
  show the change within 6 hours, with nobody acting.
- Why: G-4, G-5. The owner chose "within a few hours", by a timer in the
  site's own repository, so that no key crosses between the two
  repositories (OQ-031). 6 hours is a starting value.
- Acceptance:
  - Given a change merged to the workspace's `main` at a known time, when 6
    hours have passed, then the production site shows it.
  - Given a new result under the results root, when 6 hours have passed,
    then the project's eval page lists it.
  - Given the timer, when its definition is read, then it uses no key of
    the workspace and the workspace holds no key of the site.
- Verified by: test for the timer's rule; monitoring for the delay

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: "the example questions file" is withdrawn.

### R-021: No deploy when nothing changed

- Requirement: The timer shall start no deploy when neither the
  workspace's `main` nor the results root has changed since the last
  deploy.
- Why: The hosting plan allows 100 deployments a day (SQ-007), and a deploy
  that changes nothing spends one.
- Acceptance:
  - Given the timer runs twice with no change in between, when the second
    run ends, then no deploy was started by it.
- Verified by: test

### R-022: A privacy note

- Requirement: The site shall have a page at `/privacy` that says what the
  site counts about a visit; that a conversation lives only in the
  visitor's browser; and, as C-006 rules C006-12 and C006-15 give it, what
  the service keeps of a question, for how long, why, that no address is
  kept, and how to have a question deleted.
- Why: The owner chose to keep the hosting's page-view counts with a note
  (OQ-024). D-049, as amended, and D-059 are promises a visitor should be
  able to read. Changed by S-16 (approved 2026-12-09).
- Acceptance:
  - Given `/privacy`, when it is read, then it names the page-view counts
    and who collects them, says the conversation lives only in the
    visitor's browser, and holds the text on questions to ask-boris that
    docs/spec-amendments.md, S-16, gives.
  - Given any page, when it is read, then none says questions or answers
    are not kept or not stored.
  - Given any page, when its footer is read, then it links to `/privacy`.
- Verified by: test

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: `/privacy` says what the site counts about a visit and, for as long as the service may hold past questions, how long they were kept and how to have one deleted.

### R-023: The code carries the MIT licence

- Requirement: The site's repository shall hold an MIT licence file that
  covers the code and says that the owner's texts, CV and images are not
  covered by it.
- Why: D-040; the owner's answer (OQ-025).
- Acceptance:
  - Given the repository's root, when the licence file is read, then it is
    the MIT text followed by the sentence on what it does not cover.
- Verified by: test

### R-024: A failed or missing test run blocks the deploy

- Requirement: The production site shall be deployed only from a commit of
  the site's repository whose test run has passed.
- Why: G-9 (D-033, D-065, SQ-017; platform SPEC.md, note to R-003).
- Acceptance:
  - Given a commit whose test run failed, when the deploy step is reached,
    then nothing is deployed and the production site is unchanged.
  - Given a commit for which no test run exists, when a deploy is
    attempted, then nothing is deployed.
  - Given the hosting's settings, when they are read, then automatic
    deploys from Git are off (D-033).
- Verified by: test for the gate's rule; the hosting setting by the owner's
  checklist (D-058)

### R-025: An accessibility fault blocks the deploy

- Requirement: The test run shall fail when an automatic accessibility
  check finds a fault on any kind of page the site has.
- Why: The owner chose that accessibility blocks a deploy (OQ-023).
  Visitors on the hiring side use phones and assistive tools (OQ-029).
- Acceptance:
  - Given one page of each kind (home, resume, projects list, project,
    document, system, eval history, result, "Ask", privacy), when the
    check runs, then it reports no fault against WCAG 2.2 level AA.
  - Given a page with an image that has no text alternative, when the
    check runs, then the test run fails.
- Verified by: test

- **Changed by S-2 (An accessibility fault blocks the deploy), approved 2026-12-07.** This takes precedence over the text above where they differ (docs/spec-amendments.md, S-2):

  - Adds two page kinds to the check: an other project's page, and the
    Tokos page.

### R-026: Page scores are published with their history

- Requirement: The site shall measure a page-speed score and an
  accessibility score at every production deploy and show them, with the
  scores of earlier deploys, on the page of the project `site`.
- Why: G-9 (D-065).
- Acceptance:
  - Given three production deploys, when `/projects/site` is read, then it
    shows three measurements, each with its date, its commit and its two
    scores, newest first.
  - Given a low page-speed score, when the deploy is attempted, then it is
    not blocked: the score is published as measured (OQ-023).
  - Given a measurement that could not be taken, when the page is read,
    then that deploy is listed as "not measured", never with a score.
- Verified by: test
- Depends on: OQ-023 (which tool, at a cost of 0, and where the history is
  kept).

### R-027: Uptime is published

- Requirement: The page of the project `site` shall show the site's
  measured uptime.
- Why: G-9 (D-065, D-032).
- Acceptance:
  - Given the uptime figure of the watcher of D-032, when `/projects/site`
    is read, then it shows the figure and the period it covers.
  - Given the figure cannot be read, when the page is read, then it says
    "not measured".
- Verified by: test
- Depends on: OQ-032. The watcher belongs to `platform`; how its figure
  reaches the site without a key is not known. This requirement is not
  built until it is.

### Slice 2: eval pages

### R-028: An eval page for every project with results

- Requirement: The site shall have a page at `/projects/<project>/evals`
  for every project that has a list of results under the results root, and
  for no other project.
- Why: G-5 (D-017, D-060; C-010, rules C010-2 and C010-6).
- Acceptance:
  - Given a project with an `index.json`, when the site is built, then its
    eval page exists and its project page links to it.
  - Given a project with no folder under the results root, when the site
    is built, then it has no eval page and the build succeeds.
- Verified by: test

### R-029: The history is complete

- Requirement: A project's eval page shall list every run of its
  `index.json`, newest first, each with its date, its commit and its
  verdict.
- Why: G-5; a failed run is shown as plainly as a passed one (D-060;
  C-010, rule C010-16).
- Acceptance:
  - Given an `index.json` with a passed, a failed and a did-not-finish run,
    when the page is read, then all three are listed, in the order of the
    file.
  - Given a finished run whose entry carries `cases` and `passed`, when
    its entry is read, then it shows that many cases passed out of that
    many (C-010, rule C010-6).
  - Given a finished run whose entry carries neither, which the contract
    allows, and which has a page of its own (R-069), when its entry is
    read, then the two counts are read from the result's file.
  - Given a finished run whose entry carries neither and which R-069
    leaves to its file, when its entry is read, then it shows the verdict
    and no count.
- Verified by: test

### R-030: A run that did not finish has a reason and no score

- Requirement: A run whose verdict is `did_not_finish` shall be shown with
  its reason in words and with no count of cases, anywhere on the site.
- Why: D-060; C-010, rules C010-10 and C010-16.
- Acceptance:
  - Given a run with the reason `limit_reached`, when the history and the
    run's page are read, then both say that the day's free allowance ran
    out during the run, and neither shows a number of cases.
  - Given a reason the site does not know, when the run is shown, then it
    says "did not finish" followed by the reason's text (C010-10).
- Verified by: test


- **Changed by S-9 (approved 2026-12-08).** Where this differs, docs/spec-amendments.md, S-9, takes precedence: no score (no number of cases passed, no requirement's count against its threshold), and the result's own `reason_detail` shown as written on the run's page.
### R-031: The last run that passed is marked

- Requirement: A project's eval page shall mark the run named by
  `last_passed` as the last run that passed, and shall not call any run
  live.
- Why: `last_passed` says which version last passed its eval set, not
  that this version is deployed or can be reached (C-010, rule C010-6, as
  changed on 2026-12-06). A passed run is not a deploy: a project may pass
  before it is ever deployed (D-068), and a deploy can fail or be switched
  off afterwards. The page claims only what the list proves; whether a
  project is live is said by its phase (R-005). Changed on 2026-12-06
  after the coordinating session's review.
- Acceptance:
  - Given `last_passed` naming the second run of the list, when the page
    is read, then that run and no other is marked "last run that passed".
  - Given `last_passed` is `null` on the page of a project other than
    `evals`, when the page is read, then it says no run has passed yet and
    no run is marked.
  - Given the page of the project `evals`, when it is read, then it says
    nothing about a last run that passed: `last_passed` counts eval runs
    only and that project publishes only judge measurements, each shown
    with its own verdict (R-036).
  - Given any eval page, when it is read, then no run is described as
    live or deployed.
- Verified by: test

### R-032: A page for every result

- Requirement: The site shall have a page at
  `/projects/<project>/evals/<run id>` for every run of the list that
  R-069 does not leave to its file.
- Why: G-8: the result behind a number can be opened.
- Acceptance:
  - Given a run in the list, when its entry is followed, then its page
    opens and shows the verdict, the date, the commit and the harness
    version of the result.
- Verified by: test

### R-033: Scores are shown beside their thresholds

- Requirement: A finished run's page shall show, for each requirement of
  the result, the cases, the cases passed, the threshold and whether it was
  met.
- Why: G-5: a reader must be able to judge the number (C-010, rule
  C010-9).
- Acceptance:
  - Given a requirement with `cases` 8, `passed` 7 and `min_passed` 7, when
    the page is read, then it shows "7 of 8, at least 7 needed, met".
  - Given a percentage on the page, when it is read, then the two counts it
    was made from stand beside it.
  - Given `requirements_without_case` and `not_measured` in the result,
    when the page is read, then both are shown.
- Verified by: test

### R-034: Cases are shown in full

- Requirement: A finished run's page shall show every case of the result
  with its input, its expected values, the output, each check's outcome and
  the models that answered.
- Why: G-8; a published result holds the full text of each case (D-060).
- Acceptance:
  - Given a case that failed one check, when the page is read, then the
    case is marked failed, the failed check is named, and the input and the
    output are shown in full.
  - Given a case whose feature raised an error, when the page is read, then
    the kind of error is shown and no output.
- Verified by: test

### R-035: A judge's agreement stands beside every score it gave

- Requirement: Wherever a finished run's page shows the outcome of a
  judged check, it shall show the judge and its measured agreement with the
  owner's labels.
- Why: D-062; C-010, rule C010-12.
- Acceptance:
  - Given a judged check with a judge whose `agreed` is 19 of `cases` 20,
    when the page is read, then "19 of 20" and the judge's name stand
    beside the check's result, with a link to the measurement's own page.
  - Given a case where a judged check was not judged, when the page is
    read, then it says "not judged".
- Verified by: test

### R-036: Judge measurements are shown

- Requirement: The eval page of the project `evals` shall list the
  measurements of judges, and each measurement's page shall show the
  labelled cases with the owner's label, the judge's score and whether they
  agreed.
- Why: D-062, D-063; C-010, rule C010-13.
- Acceptance:
  - Given a result of the kind `judge_agreement`, when its page is read,
    then it shows the agreement, the two counts of disagreement and every
    labelled case.
- Verified by: test

### R-037: Usage is shown, with its marks

- Requirement: A run's page shall show what the run used of its allowance
  and the limits it was held to, marking an estimated figure as estimated
  and a lower bound as "at least".
- Why: C-010, rules C010-8 and C010-17.
- Acceptance:
  - Given `usage.estimated` true, when the page is read, then the usage is
    marked as estimated.
  - Given `usage.lower_bound` true with 300 units, when the page is read,
    then it says "at least 300 units".
- Verified by: test

### R-038: A result in a newer format

- Requirement: A result whose `format_version` the site does not know
  shall be listed as "published in a newer format" with a link to the file.
- Why: C-010, rule C010-15.
- Acceptance:
  - Given a result with `format_version` 2, when the site is built, then
    the build succeeds, the run is in the history, and its page holds only
    that sentence and the link.
- Verified by: test

### R-039: A result file that cannot be read

- Requirement: A run of the list whose file is missing or does not match
  the contract's schema shall be listed as "result could not be read" with
  a link to where the file should be.
- Why: A run must not vanish from the history (C010-16), and one broken
  file must not stop the site. Proposed here (C-010, rule C010-15 leaves it
  to the site).
- Acceptance:
  - Given a list naming a file that does not exist, when the site is
    built, then the build succeeds and the run is listed with that
    sentence and its verdict from the list.
- Verified by: test

### R-040: A list that cannot be read

- Requirement: When a project's `index.json` exists and cannot be read as
  the contract's list, the project's eval page shall say that the list of
  results could not be read and link to the file.
- Why: As R-039. Showing an older list would present stale results as
  current. Proposed here. This also holds for a list in a format version
  the site does not know; which version a list carries once a newer result
  format exists is not settled in C-010 (evals OQ-069).
- Acceptance:
  - Given an `index.json` that is not valid, when the site is built, then
    the build succeeds, the eval page exists and shows that sentence, and
    no run is listed.
- Verified by: test

### R-041: From a result to its evidence

- Requirement: A run's page shall link to the commit on GitHub, to the
  result's file, to the CI run when the result names one, and from each
  requirement's ID to that requirement in the project's spec page.
- Why: G-8.
- Acceptance:
  - Given a result whose `ci_run_url` is an address of the workspace
    repository's workflow runs on GitHub, when the page is read, then the
    four kinds of link are present.
  - Given a result without `ci_run_url`, when the page is read, then no
    link to a CI run is shown.
  - Given a `ci_run_url` that is any other address, when the page is read,
    then it is shown as text and is not a link. The value is the result
    file's own and nothing checks it when a result is published (evals
    OQ-069), so it is text from outside (R-064).
- Verified by: test

### R-069: Older results are left to their files

- Requirement: For a project with more than 200 runs, the site shall make
  a page only for the newest 200, and shall list every older run in the
  history with its date, commit and verdict and a link to its result file.
- Why: A result is never removed (C-010, rule C010-4) and every merge that
  touches a project, the harness or the model map adds one, so a history
  outgrows any build (evals OQ-034, OQ-069). No run leaves the history
  (C010-16); only its page gives way to the file. 200 is a starting value.
  Added on 2026-12-06 after the `evals` session's read of the draft; it
  has the next free number and stands here with the eval pages.
- Acceptance:
  - Given a list of 201 runs, when the site is built, then the history
    lists 201, the newest 200 have a page, and the oldest links to its file
    under the results root.
  - Given the oldest run did not finish, when the history is read, then
    its reason is shown as for any other run (R-030).
  - Given the run named by `last_passed` is older than the newest 200,
    when the site is built, then it still has a page.
- Verified by: test

### Slice 3: the "Ask" page

### R-042: The "Ask" page

- Requirement: The site shall have a page at `/ask` on which a visitor can
  type a question and send it to the service.
- Why: G-6 (D-059, D-067).
- Acceptance:
  - Given `/ask`, when it is opened, then it shows a field for a question
    and a control to send it.
- Verified by: test

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-043: The page says what a visitor should know before asking

- Requirement: The "Ask" page shall state the daily limit, that answers
  are in English, what is kept as C-006 rule C006-15 gives it, and link to
  the eval results of `ask-boris`.
- Why: D-059; BRIEF.md G-6; C006-15. Changed by S-16 (approved
  2026-12-09).
- Acceptance:
  - Given `/ask`, when it is read before any question, then it says: 10
    questions a day, shared with every demo on the site; a follow-up counts
    as a question; the count starts again at 00:00 UTC (D-047; C-006, rule
    C006-9).
  - Given the same page, when it is read, then it says the chat answers in
    English and only about the owner's work.
  - Given the same page, when it is read, then it links to
    `/projects/ask-boris/evals` and to `/privacy`.
  - Given the same page, when it is read before any question, then it
    holds the text on what is kept that docs/spec-amendments.md, S-16,
    gives, and no sentence saying that nothing is kept.
- Verified by: test

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-044: Example questions

- Requirement: The "Ask" page shall offer the example questions of the
  file `ask-boris` keeps, read when the site is built.
- Why: D-059, D-067; C-006, rule C006-14.
- Acceptance:
  - Given the file's questions at the built commit, when the page is read,
    then exactly those questions are offered.
  - Given a visitor picks one, when it is picked, then its text is placed
    in the question field and nothing is sent until the visitor sends it. A
    question costs one of the visitor's ten, so it is never spent by a
    single touch; proposed here.
  - Given the page is opened and nothing is typed or picked, when the
    examples are shown, then no request has gone to the service.
- Verified by: test

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-045: A question is sent in the contract's form

- Requirement: The page shall send a question to the service as C-006,
  rule C006-5 gives it, declared as `application/json`, without credentials
  and without anything that identifies the visitor.
- Why: C-006, rules C006-1, C006-2 and C006-5.
- Acceptance:
  - Given a question sent from the page, when the request is read, then
    its body holds `question` and `earlier_turns` and no other field, its
    content type is `application/json`, and it carries no cookie.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-046: A question the service would refuse for its length is not sent

- Requirement: The page shall not send a question that is empty or longer
  than 500 characters, and shall tell the visitor why.
- Why: C-006, rule C006-5. The visitor learns it before waiting.
- Acceptance:
  - Given 501 characters in the field, when the visitor tries to send,
    then nothing is sent and the page says the question is too long.
- Verified by: test

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-047: A follow-up carries the earlier turns

- Requirement: The page shall send with each question the most recent
  turns of the same visit that fit the contract's limits, oldest first.
- Why: D-059; C-006, rules C006-5 and C006-6.
- Acceptance:
  - Given two questions answered in a visit, when a third is sent, then
    `earlier_turns` holds the four earlier turns in order, each result's
    turn holding the `text` that was shown.
  - Given more than 6 earlier turns, or more than 4,000 characters of
    them, when a question is sent, then the oldest are left out until the
    rest fit.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-048: A conversation lives only in the open page

- Requirement: The page shall keep the turns of a visit only in the
  memory of the open page.
- Why: D-059; C-006, rule C006-6.
- Acceptance:
  - Given a visit with two answered questions, when the page is reloaded,
    then no earlier turn is shown and the next question is sent with none.
  - Given the same visit, when the browser's storage that outlives a
    reload is read, then it holds no text of a question or an answer.
- Verified by: test

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-049: The service is woken when the visitor begins

- Requirement: The page shall send one ready check when the visitor first
  types in the question field or picks an example, and at no other time.
- Why: C-006, rule C006-4. Opening the page alone wakes nothing, so a
  visitor who only reads costs the service nothing; proposed here, the
  contract allows either moment.
- Acceptance:
  - Given the page is opened and left for 10 minutes, when its requests
    are read, then none went to the service.
  - Given the visitor types a first character, when the requests are read,
    then exactly one ready check was sent.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-050: Waiting is shown as waiting

- Requirement: The page shall show "waking up" from the ready check until
  it is answered, and "working" from sending a question until its result
  arrives, and shall not accept a second question while one is being
  answered.
- Why: The service sleeps when idle (D-041) and an answer arrives all at
  once (D-067), so a visitor would otherwise look at an empty page.
- Acceptance:
  - Given a ready check that takes 5 seconds, when the page is watched,
    then it says "waking up" for those 5 seconds.
  - Given a question in flight, when the visitor tries to send another,
    then nothing is sent.
- Verified by: test, against the fake service

- **Changed by S-12 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-12, takes precedence: "waking up" and "working" each show the whole seconds waited, "waking up" says in one line that the service sleeps when nobody is asking, no second question is accepted while one is waiting or being answered, and the live region announces the change of state, not each second.

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-051: Each result is shown as what it is

- Requirement: The page shall show each of the seven results of C-006,
  rule C006-8 as its own kind, with the `text` the service sent, unchanged.
- Why: G-7; C-006, rules C006-8 and C006-9. `ask-boris` words every
  result's text (D-067).
- Acceptance:
  - Given each of the fake service's listed questions, when it is sent,
    then the page shows the result's text, and the seven kinds can be told
    apart by a visitor and by a test.
  - Given `no_capacity`, `unavailable`, `limit_reached`, `declined`,
    `does_not_know` or `invalid_request`, when it is shown, then it is not
    presented as an answer.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-052: Citations can be opened

- Requirement: The page shall show every citation of an answer with its
  number, title and section, as a link that opens the citation's address,
  and shall make each mark `[n]` in the answer lead to citation `n`.
- Why: G-8; C-006, rules C006-9 and C006-10.
- Acceptance:
  - Given an answer with two citations, when it is shown, then both are
    listed with their titles and each opens its `url`.
  - Given a citation of the kind `site`, when it is followed, then a page
    of the site opens.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-053: A suggestion and the contact pointer are offered

- Requirement: The page shall offer the `suggestion` of a declined
  question as a question the visitor can pick, and shall link to the
  site's contact section when `point_to_contact` is true.
- Why: C-006, rules C006-9 and C006-10.
- Acceptance:
  - Given a `declined` result with a suggestion, when it is picked, then
    its text is placed in the question field and nothing is sent.
  - Given a `does_not_know` result, when it is shown, then a link to the
    contact section is shown with it.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-054: A reached limit says which, and until when

- Requirement: The page shall show, for `limit_reached`, the time the
  limit starts again when the result gives one.
- Why: C-006, rule C006-11; D-047.
- Acceptance:
  - Given `limit_reached` for `per_visitor` with `resets_at`, when it is
    shown, then the page gives that time in the visitor's own time zone
    and in UTC.
  - Given `limit_reached` for `per_question`, when it is shown, then no
    time is given and the visitor can ask another question.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-055: Nothing is sent on the page's own initiative

- Requirement: The page shall send a question only when the visitor sends
  one, and shall send nothing to the service on a timer.
- Why: C-006, rules C006-4 and C006-11; a timer would keep the service
  awake (D-041).
- Acceptance:
  - Given `no_capacity`, `unavailable` or `limit_reached`, when the page is
    left open for 10 minutes, then no further request goes to the service.
  - Given any result, when the page's requests are read, then none asked
    how many questions the visitor has left.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-056: A service that cannot be reached

- Requirement: When a ready check or a question gets no response in the
  contract's form, or none within 75 seconds, the page shall say that the
  demo cannot be reached right now and link to the eval results of
  `ask-boris`, where its answers to real questions can be read.
- Why: G-7. The owner chose the message with the eval answers in place of
  a recording (OQ-021). C-006, rules C006-4 and C006-8. 75 seconds is a
  starting value: the service itself gives up at 60.
- Acceptance:
  - Given no service at the configured address, when the visitor types,
    then the page shows that message and the link, and no error text of
    the browser.
  - Given a ready check answered with anything but `200` and
    `{"ready": true}`, when it arrives, then the page shows the same
    message.
  - Given a ready check answered ready and a question then answered
    `unavailable`, when the result arrives, then it is shown as that result
    with its text (R-051), since ready says only that the service is awake
    (C-006, rule C006-4).
  - Given the message is shown, when the visitor sends a question anyway,
    then it is sent once.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-057: A kind of result the page does not know

- Requirement: A response whose `result` is none of the seven values shall
  be shown under the heading "No answer" with its `text`, and never as an
  answer.
- Why: A newer service must not make the page present a refusal as an
  answer. Proposed here. Unknown fields of a known result are ignored
  (C-006, "Versioning").
- Acceptance:
  - Given a response with `result` "something_new", when it arrives, then
    the page shows "No answer" and the text.
  - Given an `answered` result with an extra field, when it arrives, then
    it is shown as an answer.
- Verified by: test

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-058: Asking works only on the production site

- Requirement: On a deployment that is not the production site, the "Ask"
  page shall say that asking works only on bok1c4.com and shall send
  nothing to the service.
- Why: The service refuses every origin but the site's (C-006, rule
  C006-2), and a preview must not spend a visitor's questions or wake the
  service. Proposed here.
- Acceptance:
  - Given a preview deployment, when the visitor types and sends, then no
    request goes to the service and the page shows that sentence.
- Verified by: test

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### Added by S-2 (approved 2026-12-07)

Requirements R-070 to R-079, from docs/spec-amendments.md, S-2: every project the owner may show, each with its architecture; the home page and CV reordered; "clean, precise, minimal" as checkable rules.

### R-070: The projects shown

- Requirement: The projects shown shall be the seven workspace projects;
  the repositories of kind `other_repository` in ask-boris's pin file
  (R-074); the Tokos admin panel; and the card-only projects e-commerce
  platform, Rootkit and SnapSyncAi. No other.
- Why: the owner's request of 2026-12-07; the owner's word that Fairphone
  work and the crypto store stay private.
- Acceptance:
  - Given the built site, when its projects are listed, then exactly
    those appear, in the two groups of the table above.
  - Given the built site, when any page is searched, then no project page
    or card names `rust-store` or the crypto store, and no project page
    describes Fairphone work.
- Verified by: test

- **Changed by S-11 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-11, takes precedence: the card-only projects are Rootkit alone; the e-commerce platform, SnapSyncAi and Insightify's frontend are cards until ask-boris pins them, then get pages; Insightify is one project of three repositories, shown once in Work.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: the same projects, each once, in five groups: Business applications; Scripting & data processing; AI & workflow automation; Infrastructure & privacy; Web experiences & prototypes. `ask-boris` is not a card: below the groups one line names it as retired and links its page.

- **Changed by S-21 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-21, takes precedence: the line on `ask-boris` also links an article, in the same language, that says why it was retired, what its recorded runs showed and what was not measured.

- **Changed by S-22 (approved 2026-12-23).** Where this differs, docs/spec-amendments.md, S-22, takes precedence: the line below the groups does not use the name `ask-boris`, and the article it links is a guide to free AI with a section on why the assistant was retired.

### R-071: An architecture page for each other repository

- Requirement: For each repository of R-074, the site shall have a page
  that shows the repository's README, whole, at the pinned commit, with
  links to its other listed documents, each a page of its own.
- Why: "for each project ... the diagrams and the architecture ... how it
  was built".
- Acceptance:
  - Given a pinned repository, when its page is read, then every heading,
    list item, table cell and code line of its README at that commit is
    present in order (as R-010).
  - Given cross-shop, whose pinned files include `LEARNINGS.md` and
    `docs/**/*.md`, when its page is read, then each of those files has a
    page and a link.
  - Given a README with raw HTML, when its page is read, then it is shown
    as text (as R-064).
- Verified by: test

- **Changed by S-10 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-10, takes precedence: the project page has the parts of R-077, and the README whole is a page of its own, `/projects/<slug>/docs/readme`, linked first under Documents.

### R-072: Source and version of an other project's page

- Requirement: An other project's page and each of its document pages
  shall name the repository and the first seven characters of the pinned
  commit, and link to the file on GitHub at that commit and to the
  repository.
- Verified by: test

### R-073: The Tokos admin panel page

- Requirement: The site shall have a page for the Tokos admin panel that
  says only what the owner's profile says and what the owner has written
  for this page, and a diagram of the parts those two name.
- Why: the owner's word of 2026-12-07; the clean-room rule (root rule 6).
- Acceptance:
  - Given the page, when it is read, then each statement on it is in the
    profile or in the owner's text recorded in the site repository's
    `CONTENT_REVIEW.md`.
  - Given the page, when it is read, then it names no client, partner or
    person, links no repository of Tokos, and shows no code, data or
    schema of it.
  - Given the profile alone, when the page is built, then it shows: an
    online shop; a CMS and an admin panel in Next.js and TypeScript for
    products, categories, orders and order history; a notification
    service in Go that pushes new orders and product changes to the admin
    panel in real time over WebSockets; PostgreSQL with Prisma and GORM;
    and a diagram of exactly those parts.
- Verified by: test, and the owner's review of the text

- **Changed by S-3 (approved 2026-12-07).** This takes precedence over the text above (docs/spec-amendments.md, S-3): the page's text and diagram are the owner's approved text, recorded in the site repository's `CONTENT_REVIEW.md` with its origin, and nothing else; it names no client, partner, person or account, links no repository of Tokos, and shows no code, data, schema, address or key.

### R-074: One list of other repositories

- Requirement: The other repositories and the commit of each shall be the
  entries of kind `other_repository` in `ask-boris/sources/sources.yaml`
  at the built workspace commit, with their `include` patterns.
- Why: the site and ask-boris then show and cite the same text, and a
  repository changes on the site only when the owner moves its pin
  (proposed, OQ-045; ADR-0007).
- Acceptance:
  - Given the pin file at the built commit, when the site is built, then
    the other projects are exactly its `other_repository` entries, each
    at its commit.
  - Given a pin that moves, when the site next builds, then the page
    shows the new commit's README.
  - Given a pinned repository that cannot be fetched, when the site is
    built, then the build fails and the live site stays as it was.
- Verified by: test

### R-075: Diagrams of other projects are drawn

- Requirement: A Mermaid block in an other project's README or document
  shall be drawn as R-012 draws one; a block that cannot be drawn stays
  as text.
- Verified by: test

### R-076: Nothing private on a project page

- Requirement: No page or card of the site shall show code, data,
  schemas or internal architecture of Fairphone or of Tokos, or anything
  about the owner's home equipment or network.
- Verified by: the owner's review; a test that the strings the owner
  lists in the site repository's `CONTENT_REVIEW.md` as private appear on
  no page.

### R-077: A project page leads with the idea and the architecture

- Requirement: A project's page shall show, in this order, only these
  parts, each taken whole from the named source, and leave out a part
  whose source does not exist:

  | Part | Workspace project | Other repository | Tokos |
  | --- | --- | --- | --- |
  | Name, one-sentence purpose, phase | README table, STATUS.md (phase; the gate table folded) | profile | profile |
  | What it is | the brief's "Purpose" | README "What it is" | profile and the owner's text |
  | Architecture | the design's first diagram shown; its other diagrams behind one toggle | the README's diagrams | the diagram of R-073 |
  | How it was built | the design's "Summary" | README "How it works" | the owner's text |
  | Key decisions | each decision record's title and the first full sentence of its "Decision", linked | README "Design decisions" | the owner's text |
  | Documents | every document of R-009, folded behind one line | the other listed files, folded | none |

  Each part says which document it comes from.
- Why: the owner's word of 2026-12-07, choosing the prototype of
  `/projects/platform` shown in chat: a visitor needs the architecture,
  the idea and how it was built, not the list of every document first.
- Acceptance:
  - Given `/projects/platform`, when it is read, then its parts are those
    six, in that order, and each part's text is present, as written, in
    the named document.
  - Given a project with only a brief, when its page is read, then it
    shows the name, purpose, phase and "What it is", and nothing else.
  - Given a design with six diagrams, when its page is opened, then one
    diagram is drawn and the other five are behind one toggle.
  - Given any project page, when it is opened, then the list of documents
    is folded.
- Verified by: test


- **Changed by S-8 (approved 2026-12-08).** Where this differs, docs/spec-amendments.md, S-8, takes precedence: the first part is "Name, one-sentence purpose, phase, and a link to its eval results when the project has a list of results (R-008, R-028)".

- **Changed by S-10 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-10, takes precedence: for an other repository, the purpose is the first sentence of the README's "What it is" (with none, of its first section after the title), "How it was built" leaves out the diagrams shown under Architecture, and Documents lists the README's page first.

- **Changed by S-11 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-11, takes precedence: a repository's page that is part of a project of several says so in its first part and links the project's other pinned repositories.

- **Changed by S-13 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-13, takes precedence: the first part also holds a link to the project's demo when it has one on the site (R-008); today only `ask-boris`, to `/ask`.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: a page may also hold, after its first part, "Why it exists", "Approach" and "What it showed", and case notes, in the site's own words, each with its source in the site repository's `CONTENT_REVIEW.md`. No page links a demo on the site.

### R-078: Clean and precise, checked

- Requirement: The site shall carry only what informs a visitor, by
  these checkable rules:
  1. The home page has exactly these sections, in this order: the hero,
     Selected work, Experience, About, Contact; Selected work shows at
     most four cards, then one line for each other selected project.
  2. A project card holds its name, its one-sentence purpose, the phase
     for a workspace project, and links to its page, repository and demo
     where they exist. No bullet list and no list of technologies on a
     card; those are on the project's page.
  3. A project page holds only the parts of R-077.
  4. Decoration that carries no information is removed: the decorative
     prompt lines above sections and headings (for example
     `boris@prtf:~/workspace$ cat README.md`), the hero's line-number
     gutter, the fixed status line at the bottom of the window, and the
     `#` glyph before headings. The colours, the font, the pane borders
     and their titles stay (the owner's answer of 2026-12-07).
  5. The shell stays as a way to move around and read the site. It keeps
     `help`, `ls`, `cat`, `open`, `contact`, `resume`, `cv` and `clear`,
     and the files `about.md`, `contact.md`, `experience.md`,
     `resume.txt` and `work/`. It loses `neofetch`, `whoami`, `git`,
     `uname`, `date`, `echo`, `pwd`, `history`, `theme` and `cd`, and the
     entries of the removed sections: `skills`, `infra`, `ai`,
     `skills/`, `infra.md` and `ai-workflow.md`.
  6. Every diagram and figure on a project page is taken from a source
     document named on the page; the site draws no diagram and states no
     number of its own about a project.
- Why: "clean percise minimalistic but also full of useful infromation"
  (the owner, 2026-12-07), made checkable.
- Acceptance: one test per rule, on the built site; rule 4 by reading
  the built pages for the removed elements.
- Verified by: test

- **Changed by S-4 (approved 2026-12-07).** Where this differs, docs/spec-amendments.md, S-4, takes precedence: every project in Work, grouped by category; the home page order is the hero, Work, Experience, About, Contact.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: rule 1 is replaced by R-002; a card may also hold why the project exists and, folded, the approach and the outcome (rule 2); the pane titles may go and the palette is the site's own (rule 4); rule 5 is withdrawn, since the site has no shell. Rules 3 and 6 hold.

- **Changed by S-23 (approved 2026-12-24).** Where this differs, docs/spec-amendments.md, S-23, takes precedence: in rule 4, "the font" is two fonts: the monospace font for headings and labels, and Hanken Grotesk, kept in the site's repository, for running text.

### R-079: The CV is one page

- Requirement: `/resume` and its PDF shall fit one A4 page at most and
  hold, in this order: the name and a headline naming the roles the owner
  wants (the hero's role line); a summary of two or three lines; Experience
  with what each role delivered; Selected projects (ask-boris, evals,
  platform, one line each with its link and its true phase, then one or
  two others); one compact skills block; Education.
- Why: "for cv we want to keep 1 page max pdf" (the owner, 2026-12-07);
  the CV tells the same story as the home page in the same order.
- Acceptance:
  - Given the PDF made from `/resume`, when it is opened, then it has
    exactly one page.
  - Given `/resume`, when it is read, then its sections are in that
    order and its headline equals the hero's role line.
  - Given a project on the CV, when its line is read, then its phase is
    the phase on its project page.
  - Given any statement on the CV, when the site repository's
    `CONTENT_REVIEW.md` is read, then the statement's source is recorded
    there (the site repository's existing rule).
- Verified by: test (page count, order, headline); the owner's review
  of the wording

- **Changed by S-17 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-17, takes precedence: five CVs, the owner's accepted text of 2026-12-09, each one A4 page and offered as a PDF from `/resume`, which shows the AI and forward deployed one; sections headline, where and how, Summary, Skills, Experience, Projects, Education, Languages; no Fairphone fact beyond today's `data/experience.ts`; the workspace counts recounted at build.
- **Changed by S-18 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-18, takes precedence: no CV has a portfolio-workspace entry or its counts line; ask-boris and platform are named, and the e-commerce platform, rpg-campaign-manager, Rootkit and fp-arena are on none.
- **Changed by S-19 (approved 2026-12-09).** Where this differs, docs/spec-amendments.md, S-19, takes precedence: a CV may name a project in build, marked so, with its gate state of 2026-12-09, and a line of the projects next; no CV names cross-shop.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: five CVs in each language, ten PDFs, each one A4 page; sections Summary, Experience, Projects, Skills, Education, Languages; the headlines, the roles and the Fairphone facts are those S-20 gives.

### R-080: A diagram opens full-window

- Requirement: Every drawn diagram shall open, by a click or from the
  keyboard, in a view that fills the window, where it can be zoomed in
  and out, moved by dragging, and fitted to the window, and which closes
  back to the page.
- Why: the owner's request of 2026-12-08; a large diagram is unreadable
  at the width of the text column (S-6).
- Acceptance: as listed under S-6 in docs/spec-amendments.md.
- Verified by: test

### R-081: Disclosures beside the results

- Requirement: When `<project>/evals/DISCLOSURES.md` exists in the
  workspace at the built commit, the project's eval page shall show it
  whole, before the history, with a link to its source; and every run page
  of that project shall link to it before its scores. When the file does
  not exist, neither page says anything about disclosures.
- Why: the owner's standing rule: every relaxation of an eval and every
  change made after a failed run is disclosed, so a reader can judge the
  numbers (S-7). The text is the project's own.
- Acceptance: as listed under S-7 in docs/spec-amendments.md.
- Verified by: test

### R-082: A question sent while the service wakes is held, then sent once

- Requirement: While the page shows "waking up", the visitor shall be able
  to type and send a question. The page shall hold that question and send
  it once, when the ready check answers ready, and shall show "working"
  from then. If the ready check answers anything else or 75 seconds pass,
  the page shall show R-056's message and send nothing; the question stays
  in the field, so the visitor can send it anyway (R-056).
- Why: the visitor need not watch the service wake before asking (S-12).
- Acceptance: as listed under S-12 in docs/spec-amendments.md.
- Verified by: test, against the fake service, with a controlled clock

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### Added by S-20 (approved 2026-12-22)

### R-083: English and Serbian

- Requirement: The home page, the blog and its articles, the CVs, the privacy note, the projects list and a short page
  for each project shall exist in English and in Serbian (Latin script), the Serbian ones under `/sr`. Workspace
  documents, eval pages and code stay in English, and a Serbian page that links one says so.
- Why: the owner's clients are in Serbia and abroad.
- Acceptance:
  - Given a page that exists in both languages, when its language link is followed, then the same page opens in the other.
  - Given a Serbian page fetched without running scripts, when it is read, then its language is declared as `sr-Latn`.
  - Given a page in both languages, when its head is read, then each names the other as its alternate.
- Verified by: test.

### R-084: The blog

- Requirement: The site shall have a blog at `/blog` and `/sr/blog`, whose articles are files in the site's repository,
  each with the same slug, sections and sources in both languages.
- Rules:
  1. An article is published only by a pull request the owner merges. Nothing is generated or published on its own.
  2. A statement about the owner's own work has its source in `CONTENT_REVIEW.md`. Facts about a product or a price link
     the source they were taken from.
  3. An example or a simulation uses made-up data, says so, and makes no request. No client, and no client's code, data
     or schema, appears (root rule 6).
  4. Interactive examples work with the keyboard and at 360 pixels (R-061, R-062), and the article's text can be read
     without scripts (R-019).
  5. `/blog/knowledge.json` holds only published text and its source links.
- Acceptance:
  - Given each article, when both versions are read, then they have the same number of sections and sources.
  - Given an article with an example, when it is opened, used and closed with only the keyboard, then focus returns to
    the control that opened it.
  - Given any article, when its requests are read, then R-067 holds.
- Verified by: test; the owner's review of the text.

- **Changed by S-21 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-21, takes precedence: an article may show a project of the owner's on its topic; it then says whether the project is finished, being built or only an idea, and links its page.

- **Changed by S-22 (approved 2026-12-23).** Where this differs, docs/spec-amendments.md, S-22, takes precedence: no article's text uses the name `ask-boris`; the old article's address leads to the new one.

- **Changed by S-23 (approved 2026-12-24).** Where this differs, docs/spec-amendments.md, S-23, takes precedence: a section may show system diagrams drawn by the site, each a made-up example that says so, the same in both languages, with every numbered box's step as text; an article shows its author, date, reading time, sections and the previous and next article.

- **Changed by S-24 (approved 2026-12-29).** Where this differs, docs/spec-amendments.md, S-24, takes precedence: a diagram is either a made-up example that says so, or a drawing of a system of the owner's that the article describes, which says that it is real, shows only what a public repository of the owner's or `PROJECT_ARCHITECTURE.md` states, has its source in `CONTENT_REVIEW.md`, and shows no client's system.

- **Changed by S-25 (approved 2026-12-29).** Where this differs, docs/spec-amendments.md, S-25, takes precedence: a diagram that `CONTENT_REVIEW.md` records as a drawing of a real system of the owner's says that the system is real and lists its steps, and every other diagram says that it is a made-up example. The diagrams recorded so are the note-taker's and the knowledge notes'.

### R-085: The studio's link

- Requirement: While no address of the studio's site is set for the build, the home page shall show the studio's link as
  text marked "Coming soon" ("Uskoro"), which cannot be followed, and shall not mention the studio's assistant. When an
  address is set, it shall show the link and one sentence on the assistant, without its name.
- Acceptance: given a build of each kind, when `/` and `/sr` are read, then they show the one or the other.
- Verified by: test.

### R-086: A page describes itself

- Requirement: Every page of the site's own shall carry its own title and description, its own address as the canonical
  one, and the share image, for a search engine and for a site that shows a link's preview. A page that exists in both
  languages names both and a default. An article says when it was written, and the site, the blog and each article
  describe themselves as structured data.
- Why: the owner, 2026-12-24: SEO. Before, the blog, the CVs and the projects showed the site's title in a preview.
- Acceptance: given one page of each kind in each language, when its head is read, then the title a preview shows is
  the page's own and not the site's, its address is the page's own, and the share image is named.
- Verified by: test.
- Added by S-23 (approved 2026-12-24), docs/spec-amendments.md.

### R-087: Motion is an extra

- Requirement: The site may animate how a page and its parts arrive, mark what is under the pointer and show how far
  down a page the reader is. None of it shall carry information. For a visitor who asked for less motion, in print, and
  without scripts, nothing moves and nothing is hidden (R-019). Motion shall not lower a page's score (R-026) or move
  content after it is shown.
- Why: the owner, 2026-12-24: animations in the manner of the studio's site.
- Acceptance: given an article with motion on, when it is opened, then a section below the first screen appears when
  it is scrolled to; given less motion asked for, or scripts off, then every section is shown from the start.
- Verified by: test; R-026's measurement after release.
- Added by S-23 (approved 2026-12-24), docs/spec-amendments.md.

## Quality requirements

### R-059: The site costs nothing

- Requirement: What the site uses of its hosting, its CI and every other
  provider shall be billed at 0.
- Acceptance: The hosting plan's usage page shows no charge and no limit
  reached for the month; deployments stay under 30 a day, which the timer
  of R-020 and R-021 cannot exceed on its own. Recorded monthly by the
  owner's checklist (D-058) until `platform` publishes cost (C-012).
- Verified by: monitoring
- Why: D-044.

### R-060: The site runs no server code

- Requirement: Every page of the site shall be built ahead of time, and
  the site shall run no code on a server when a page is requested.
- Acceptance: A test reads the build's output and fails when it holds a
  server-side function or route.
- Verified by: test
- Why: D-067: the site runs no server code and holds no secret for
  `ask-boris`. It also keeps the hosting's function time at 0 (SQ-007).

### R-061: Pages fit a narrow screen

- Requirement: Every new page shall be usable at a width of 360 CSS pixels
  without sideways scrolling of the page.
- Acceptance: A test opens one page of each new kind at that width and
  finds no content wider than the screen, except a table, a diagram or a
  code block that scrolls inside its own box.
- Verified by: test
- Why: OQ-029; visitors on the hiring side read on phones.

### R-062: Everything works from the keyboard

- Requirement: Every function of the new pages shall be reachable and
  usable with the keyboard alone.
- Acceptance: A test asks a question, picks an example, opens a citation
  and moves from a project to a document using only keys. The existing
  keyboard shortcuts keep working and are not triggered while typing in the
  question field.
- Verified by: test
- Why: The existing site is built for the keyboard; R-025 covers what an
  automatic check can find, this covers use.

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: no question is asked on the site; the chords are `g` followed by `h`, `w`, `p`, `e`, `c`, `r`, `b` or `d`, as S-20 lists them, they keep the visitor's language and are ignored while typing.

### R-063: A build stays short

- Requirement: A build of the site shall finish within 10 minutes with the
  workspace's documents and 1,000 results for each of four projects, of
  which R-069 gives 200 a page.
- Acceptance: A test builds the site against a generated results root of
  that size, each result of about 70 cases, and measures the time. 10
  minutes and 1,000 results are starting values.
- Verified by: test
- Why: Results are never removed (C-010, rule C010-4), so the history
  grows without end (evals OQ-034).

## Safety and data requirements

### R-064: Text from outside is never run

- Requirement: The site shall show the text of a document, of a result and
  of the service's response as text, and shall never run it as script or
  render markup it carries beyond Markdown's own.
- Why: Case inputs, model outputs and answers are text the owner did not
  write by hand. C-006, rule C006-9 requires it for an answer.
- Acceptance:
  - Given an answer whose `text` holds a script tag, when it is shown,
    then the tag appears as characters and nothing runs.
  - Given a result whose case output holds markup, when its page is read,
    then the markup appears as characters.
  - Given a document with raw HTML that holds a script, when its page is
    read, then no script from it runs.
- Verified by: test

### R-065: No question or answer text leaves the page

- Requirement: The site shall send the text of a question, a turn or an
  answer nowhere but to the service in the request of R-045.
- Why: D-049; C-006, rule C006-12.
- Acceptance:
  - Given a marker phrase asked as a question and present in the answer,
    when every request the page made is read, then the phrase is in the
    one request to the service and in no other, the analytics included.
  - Given the same visit, when the page's address is read, then it does not
    hold the phrase.
- Verified by: test, against the fake service

- **Withdrawn by S-20 (approved 2026-12-22).** The site has no "Ask" page. The text above is kept as the record of what was built.

### R-066: The site holds no key

- Requirement: The site's repository and its built pages shall hold no
  key, token or password.
- Why: D-067; both repositories are public (D-037, D-057). The key that
  lets CI deploy lives only in the CI's secret store, set by the owner.
- Acceptance:
  - Given the repository's history and a build's output, when a secret
    scan runs over them in the test run, then it finds nothing.
- Verified by: test

### R-067: Requests go only where the privacy note says

- Requirement: A page of the site shall make requests only to the site
  itself, to the hosting's page-view counter and, on the "Ask" page, to the
  service.
- Why: R-022 is a promise; this makes it checkable.
- Acceptance:
  - Given one page of each kind opened in a browser, when its requests are
    read, then every one goes to one of those three.
- Verified by: test

- **Changed by S-20 (approved 2026-12-22).** Where this differs, docs/spec-amendments.md, S-20, takes precedence: requests go only to the site itself and to the hosting's page-view counter.

### R-068: Pages are made only from the named sources

- Requirement: The build shall make pages only from the site's own
  repository, the files of R-009, the example questions file and the
  results root.
- Why: Root rule 6: no client or employer code, data or schemas. Nothing
  reaches a public page by accident.
- Acceptance:
  - Given a file of the workspace outside R-009, such as a source file,
    when the site is built, then no page shows its content.
- Verified by: test

## Interfaces

Each with its entry in ../shared/CONTRACTS.md. No schema is repeated here.

| Contract | Role | What the site uses it for | State |
| --- | --- | --- | --- |
| C-006 Question answering | None since S-20; was Consumer | The "Ask" page (R-042 to R-058) | Active since 2026-12-06; read at version 1.1 (S-16; 1.0 by S-14, 0.6 by S-1 before) |
| C-010 Eval result | Consumer | The eval pages (R-028 to R-041) | Proposed, format version 1; Active when this spec is approved |
| C-001 Deployment | Consumer in part | Only the gate duty: R-024 | Active. The site writes no project description (P-009) |
| C-002 Telemetry in | None | Nothing: the site runs no server code (R-060) | Active for others. The site asks to be removed as a consumer (P-009) |
| C-012 Published numbers | Consumer, later | Platform's numbers; perhaps R-027 | Proposed, not defined; slice 4 |
| C-013 Reachability signal | Consumer, later | Offline demos | Proposed, not defined; slice 4 |

Two more things cross a project boundary and are not contracts of their
own today:

- **Documents and STATUS.md.** Every project's documents are read by the
  build (D-064); the form of STATUS.md the site relies on is fixed in
  ../shared/CONVENTIONS.md. R-005 to R-007 and R-009 to R-014 rest on it.
- **The site's pages as source material of `ask-boris`.** `ask-boris`
  reads and cites pages of the site (ask-boris BRIEF.md; C-006, rule
  C006-10) and has no reader for them yet (ask-boris OQ-017 (c)). What the
  site offers for it is R-017 to R-019: fixed addresses, a complete
  sitemap, and text readable without scripts. No contract records this
  (P-010, OQ-033).

### The site's agreement to C-006, version 1.1

Ended by S-20 (approved 2026-12-22): the site no longer calls the service. The text below is the record.

Changed by S-16 (approved 2026-12-09): the site agrees to version 1.1. No request, field, result or status changes, and the path stays `/v1`. C006-12 now says the service keeps a 14-day question log, and the new C006-15 has the page say so before a visitor's first question: R-022 and R-043 do. `ask-boris` switches the log on only after the site says its pages do.

Changed by S-14 (approved 2026-12-09): the site agrees to version 1.0, in which no rule changes its meaning from 0.6 and the path stays `/v1`; its C006-4 gives the measured wake time, which settles point 6 below. The text below was written for 0.6 and holds for 1.0.

The site agrees that the visitor's browser calls the service directly
(D-067; C-006, rule C006-1). That settles OQ-016 on the site's side: the
rules marked "browser-direct" hold.

The site agrees to every rule of version 0.6 as written. It agreed to
version 0.5 with seven points (P-007); version 0.6 settles all but one
(S-1, owner in chat, 2026-12-06):

1. **Every response readable by the page (C006-2).** Settled: every
   response of both requests, whatever its status, is readable by the
   site's origin, and the browser's preliminary request is answered.
2. **The site's origin (C006-2).** Settled: one origin,
   `https://bok1c4.com`; `www.bok1c4.com` and preview deployments are not
   the site.
3. **The example questions file (C006-14).** Settled:
   `ask-boris/sources/example-questions.yaml`, one key `questions`, a list
   of 3 to 6 questions of at most 500 characters each, in the order the
   page may show them. R-044 reads it.
4. **The form of `resets_at` (C006-9).** Settled: `YYYY-MM-DDTHH:MM:SSZ`.
5. **The ready check (C006-4).** Settled by version 0.5: ready says only
   that the service is awake.
6. **Waiting times (C006-4, C006-8; ask-boris OQ-023).** Settled by version
   1.0 (S-14): measured in production on 2026-12-09, a sleeping service
   answered the ready check in about 4 seconds and a question in about 17,
   waking included. R-056's 75 seconds hold: waking takes about 4 of the 15
   seconds they leave beyond the 60 the contract gives a question.
7. **The fake service (ask-boris R-046).** Settled: it needs only Python's
   standard library, answers the preliminary request when started with
   `--origin`, and can wait before answering (`--ready-delay`,
   `--question-delay`). Checked by the site session on 2026-12-06 by
   running it from ask-boris pull request 165: the preliminary request
   answered 204, and responses with 200, 400, 429 and 503 each carried
   the permission for the given origin.

Version 0.6 also says that the contract stays `0.x` until the service's
first production deploy, that below `1.0` every change raises only the
minor number, and that every change needs the agreement of both sides and
the owner's approval. The site agrees: no change reaches the "Ask" page
without the site's agreement.

### The site's agreement to C-010, format version 1

The site agrees to every rule as written, read on 2026-12-06 with the
changes to rule C010-6 merged that day, and meets the reader rules
C010-10 (unknown reason, R-030), C010-15 (unknown version, R-038), C010-16
(R-029, R-030) and C010-17 (R-037). Six points were raised (P-008);
points 2 to 4 are open:

1. **A project without results.** Settled: rule C010-6 now says that a
   project with no published result has no folder and that a reader takes
   the absence of `<project>/index.json` as "no result yet". R-028 does
   that.
2. **The results root (C010-1; SQ-019).** The site agrees to what `evals`
   proposes, the root of a branch `eval-results`. Slice 2 is not built
   until it is settled.
3. **Learning of a new result (C010-5; evals OQ-047).** Settled on the
   site's side by the timer of R-020: no notification and no key are
   needed.
4. **How large a history may grow (evals OQ-034).** The site gives the
   newest 200 runs of a project a page and leaves older ones to their
   files (R-069); R-063 sets what the build must stand.
5. **"Live" (C010-6).** Settled: the rule no longer calls the run
   `last_passed` names the live version, and R-031 marks it only as the
   last run that passed.
6. **Counts in the list.** Settled: an entry of a finished eval run may
   carry `cases` and `passed`. They are optional, and R-029 says what the
   history shows with and without them.

Open on the provider's side and not needed by any requirement here: which
format version a list carries once a newer result format exists (R-040
holds either way), and whether a result's `ci_run_url` is checked when it
is published (R-041 holds either way) (evals OQ-069).

## Eval plan

None. The site has no AI feature (D-065). The answers on the "Ask" page
are measured by the eval set of `ask-boris`, and the eval pages show the
results `evals` produces. In place of an eval result the site publishes
its test gate (R-024, R-025), its page scores (R-026) and its uptime
(R-027).

## Out of scope

- Slice 4 of BRIEF.md: demos of the later projects, the offline state with
  recorded demos (D-036, C-013), and platform's published numbers on its
  page (C-012). Until then `platform`'s page has a status part and its
  documents only.
- Any change to how an answer or a result is produced.
- A search over the site.
- Linking `R-NNN` IDs in running text. The same number exists in every
  project's spec, so the text alone does not say which is meant. Only the
  IDs inside a result are linked (R-041).
- Redirects for documents renamed in the workspace (R-017).
- Languages other than English and Serbian (R-083; S-20).
- A chart of results over time. The history table of R-029 is what this
  spec requires; a chart may be added by a spec change once real results
  exist.

## Traceability

Tests live in the site's repository and name the requirement they prove.
The state below is from 2026-12-06: the named pull requests of
`bok1c4/prtf` are merged, their tests run on every change there, and the
site built from them is live.

| Requirement | Test or eval case | Status |
| --- | --- | --- |
| R-001 Existing pages stay | Test | Written; Tests in bok1c4/prtf#25, bok1c4/prtf#35, merged; changed for S-2 and S-4 in bok1c4/prtf#42, merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-002 Home page leads with the AI work | Test; owner's review | Written; bok1c4/prtf#35, bok1c4/prtf#42, merged; the role line in bok1c4/prtf#44, merged, changed by S-5 in bok1c4/prtf#45, merged; the hero's line and link to `/ask` (S-15) in bok1c4/prtf#64, merged; the line changed by S-16 in bok1c4/prtf#67, merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-003 Projects list | Test | Written; bok1c4/prtf#28, bok1c4/prtf#30, bok1c4/prtf#42, merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-004 A page for every project | Test | Written; bok1c4/prtf#30, merged |
| R-005 The phase shown is the phase recorded | Test | Written; bok1c4/prtf#28, bok1c4/prtf#30, merged |
| R-006 The gate table shown | Test | Written; bok1c4/prtf#28, bok1c4/prtf#30, merged |
| R-007 A status that cannot be read | Test | Written; bok1c4/prtf#28, bok1c4/prtf#30, merged |
| R-008 A part appears only when it exists | Test | Written; bok1c4/prtf#30, bok1c4/prtf#62 (the demo link, S-13), merged |
| R-009 Documents as pages | Test | Written; bok1c4/prtf#28, bok1c4/prtf#30, merged |
| R-010 A document is shown as written | Test | Written; bok1c4/prtf#29, bok1c4/prtf#30, merged |
| R-011 Source and version of a document | Test | Written; bok1c4/prtf#30, merged |
| R-012 Diagrams are drawn | Test | Written; bok1c4/prtf#32, merged |
| R-013 Links between documents | Test | Written; bok1c4/prtf#29, merged |
| R-014 Decision and contract numbers are links | Test | Written; bok1c4/prtf#29, merged |
| R-015 The system page | Test | Written; bok1c4/prtf#30, merged; changed by S-21, tests in bok1c4/prtf#74, open |
| R-016 Navigation | Test | Written; bok1c4/prtf#31, bok1c4/prtf#42, bok1c4/prtf#62 (ask), merged; changed by S-20 and S-21, tests in bok1c4/prtf#74, open |
| R-017 Addresses are fixed | Test | Written; bok1c4/prtf#28, bok1c4/prtf#31, merged; tests to change with S-2; changed by S-20 and S-21, tests in bok1c4/prtf#74, open |
| R-018 The sitemap | Test | Written; bok1c4/prtf#31, merged; tests to change with S-2; changed by S-20 and S-21, tests in bok1c4/prtf#74, open |
| R-019 Readable without scripts | Test | Written, slice 1 part; bok1c4/prtf#30, bok1c4/prtf#32, merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-020 Follows the workspace within six hours | Test; monitoring | Written; bok1c4/prtf#27, merged, and #38 (the timer), merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-021 No deploy when nothing changed | Test | Written; bok1c4/prtf#27, merged, and #38 (the timer), merged |
| R-022 A privacy note | Test | Written; bok1c4/prtf#33, merged; what is kept of a question (S-16) in bok1c4/prtf#67, merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-023 The MIT licence | Test | Written; bok1c4/prtf#26, merged |
| R-024 Test gate | Test; owner's checklist | Written; bok1c4/prtf#38, merged; the hosting setting by the owner's checklist |
| R-025 Accessibility gate | Test | Written; bok1c4/prtf#34, merged |
| R-026 Page scores published | Test | Written; bok1c4/prtf#39, merged |
| R-027 Uptime published | Test | Not written; waits on OQ-032 |
| R-028 An eval page for every project with results | Test | Written; bok1c4/prtf#47, bok1c4/prtf#48, merged |
| R-029 The history is complete | Test | Written; bok1c4/prtf#48, merged |
| R-030 Did not finish: a reason and no score | Test | Written; bok1c4/prtf#48, bok1c4/prtf#49, merged; changed by S-9, its test in bok1c4/prtf#54, merged |
| R-031 The last run that passed is marked | Test | Written; bok1c4/prtf#48, merged |
| R-032 A page for every result | Test | Written; bok1c4/prtf#49, merged |
| R-033 Scores beside their thresholds | Test | Written; bok1c4/prtf#49, merged |
| R-034 Cases in full | Test | Written; bok1c4/prtf#49, merged |
| R-035 A judge's agreement beside its scores | Test | Written; bok1c4/prtf#50, merged |
| R-036 Judge measurements | Test | Written; bok1c4/prtf#50, merged |
| R-037 Usage with its marks | Test | Written; bok1c4/prtf#49, merged |
| R-038 A result in a newer format | Test | Written; bok1c4/prtf#47, bok1c4/prtf#48, bok1c4/prtf#49, merged |
| R-039 A result file that cannot be read | Test | Written; bok1c4/prtf#47, bok1c4/prtf#48, bok1c4/prtf#49, merged |
| R-040 A list that cannot be read | Test | Written; bok1c4/prtf#47, bok1c4/prtf#48, merged |
| R-041 From a result to its evidence | Test | Written; bok1c4/prtf#49, merged |
| R-042 The "Ask" page | Test | Withdrawn by S-20; was: Written; bok1c4/prtf#61, merged |
| R-043 What a visitor should know before asking | Test | Withdrawn by S-20; was: Written; bok1c4/prtf#61, merged; what is kept (S-16) in bok1c4/prtf#67, merged |
| R-044 Example questions | Test | Withdrawn by S-20; was: Written; bok1c4/prtf#62, merged |
| R-045 A question in the contract's form | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#59, merged |
| R-046 Length of a question | Test | Withdrawn by S-20; was: Written; bok1c4/prtf#60, merged |
| R-047 A follow-up carries the earlier turns | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#59, bok1c4/prtf#60, merged |
| R-048 A conversation lives only in the open page | Test | Withdrawn by S-20; was: Written; bok1c4/prtf#61, merged |
| R-049 The service is woken when the visitor begins | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#60, bok1c4/prtf#63, merged |
| R-050 Waiting is shown as waiting | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#60, bok1c4/prtf#61, merged |
| R-051 Each result is shown as what it is | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#61, merged |
| R-052 Citations can be opened | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#61, merged |
| R-053 Suggestion and contact pointer | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#61, merged |
| R-054 A reached limit says which, and until when | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#61, merged |
| R-055 Nothing sent on the page's own initiative | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#60, bok1c4/prtf#63, merged |
| R-056 A service that cannot be reached | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#59, bok1c4/prtf#61, bok1c4/prtf#63, merged |
| R-057 An unknown kind of result | Test | Withdrawn by S-20; was: Written; bok1c4/prtf#59, bok1c4/prtf#61, merged |
| R-058 Asking only on the production site | Test | Withdrawn by S-20; was: Written; bok1c4/prtf#60, merged |
| R-059 The site costs nothing | Monitoring | Checked 2026-12-09 (T-28, the first monthly check): Vercel Hobby, no charge, no limit reached; at most 10 deploys a day; public repository's CI |
| R-060 No server code | Test | Written; bok1c4/prtf#25, merged |
| R-061 Narrow screens | Test | Written; bok1c4/prtf#34, merged |
| R-062 Keyboard | Test | Written; bok1c4/prtf#34, bok1c4/prtf#63 (the Ask page), merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-063 A build stays short | Test | Written; bok1c4/prtf#51, merged; see OQ-057 |
| R-064 Text from outside is never run | Test | Written, documents part; bok1c4/prtf#29, merged; results part, bok1c4/prtf#49, merged |
| R-065 No question or answer text leaves the page | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#63, merged |
| R-066 The site holds no key | Test | Written; bok1c4/prtf#38, merged |
| R-067 Requests only where the privacy note says | Test | Written; bok1c4/prtf#32, bok1c4/prtf#63 (one page of each kind, the Ask page included), merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-068 Pages only from the named sources | Test | Written; bok1c4/prtf#28, merged |
| R-069 Older results are left to their files | Test | Written; bok1c4/prtf#51, merged |
| R-070 The projects shown | Test | In part; bok1c4/prtf#42, merged; the crypto store off the CV in bok1c4/prtf#44, merged; other repositories wait on C-015; changed by S-20 and S-21, tests in bok1c4/prtf#74, open |
| R-071 An architecture page for each other repository | Test | Not written |
| R-072 Source and version of an other project's page | Test | Not written |
| R-073 The Tokos admin panel page | Test | Written; bok1c4/prtf#41, merged |
| R-074 One list of other repositories | Test | Not written |
| R-075 Diagrams of other projects are drawn | Test | Not written |
| R-076 Nothing private on a project page | Test | In part; the private-name check on every built page, bok1c4/prtf#43, merged |
| R-077 A project page leads with the idea and the architecture | Test | Written; bok1c4/prtf#40, merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-078 Clean and precise, checked | Test | In part; rules 1 to 3 in bok1c4/prtf#40, bok1c4/prtf#42, merged; rules 4 to 6 not written; changed by S-20, tests in bok1c4/prtf#74, open |
| R-079 The CV is one page | Test | Written; bok1c4/prtf#44, merged; S-5 in bok1c4/prtf#45, merged; changed by S-20, tests in bok1c4/prtf#74, open |
| R-080 A diagram opens full-window | Test | Written; bok1c4/prtf#46, merged |
| R-081 Disclosures beside the results | Test | Written; bok1c4/prtf#52, merged |
| R-082 A question sent while waking is held | Test against the fake | Withdrawn by S-20; was: Written; bok1c4/prtf#60, bok1c4/prtf#61, merged |
| R-083 English and Serbian | Test | In bok1c4/prtf#74, open |
| R-084 The blog | Test; owner's review | In bok1c4/prtf#74, open; changed by S-21, tests in bok1c4/prtf#74, open |
| R-085 The studio's link | Test | In bok1c4/prtf#74, open |
| R-086 A page describes itself | Test | Written; on the branch `feat/motion-typography-seo` of bok1c4/prtf, open |
| R-087 Motion is an extra | Test; R-026's measurement | Written; on the branch `feat/motion-typography-seo` of bok1c4/prtf, open |

## Proposed here

What no earlier decision covers, approved with this spec:

- Starting values: 6 hours (R-020), 75 seconds (R-056), 10 minutes and
  1,000 results (R-063), 200 runs with a page (R-069), 30 deployments a
  day (R-059), 360 pixels (R-061).
- A broken STATUS.md, result file or list of results is shown as "could
  not be read" and does not stop the build (R-007, R-039, R-040).
- CLAUDE.md files get no page (R-009).
- `D-NNN` and `C-NNN` become links; `R-NNN` in running text does not
  (R-014, "Out of scope").
- The fixed addresses of R-017, and no redirect for a renamed document.
- The ready check is sent when the visitor begins, not when the page opens
  (R-049).
- Picking an example or a suggestion fills the field and sends nothing
  (R-044, R-053).
- An unknown kind of result is shown as "No answer" (R-057).
- Asking is turned off outside the production site (R-058).
- WCAG 2.2 level AA as the measure of R-025.

## Open questions

See OPEN_QUESTIONS.md. The ones this spec depends on:

- OQ-017: the results root, with `evals` and `platform` (SQ-019). Blocks
  building slice 2.
- OQ-018: who turns off automatic deploys and stores the deploy key
  (R-024). Needs the owner at build time.
- OQ-023: the tool and the place for page scores (R-026). For the design.
- OQ-028: the home page's wording (R-002). Needs the owner.
- OQ-032: how the uptime figure reaches the site (R-027).
- OQ-033: what `ask-boris` needs from the site's pages as source material.
- The points on C-006 and on C-010 under "Interfaces": one open on
  C-006 (waiting times), three on C-010.

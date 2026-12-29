# Spec amendments: site

Changes to the approved SPEC.md, each written here first and applied to
SPEC.md only after the owner approves it in chat (D-008, D-019). S-1
(C-006 read at version 0.6) was applied directly on 2026-12-06 and is
recorded in SPEC.md's header.

## S-2: every project listed, each with its architecture

- Status: Approved 2026-12-07, by the owner in the site session's chat
  ("Approve S-2"); applied to SPEC.md the same day
- Asked: 2026-12-07, by the owner in the coordinating session's chat,
  relayed: "we want to improve our portfolio website instead of having the
  skills tree and how i work with ai. We want to list the projects that we
  have built also for each projects section we should be able to see the
  diagrams and the architecture and etc... How it was built just like for
  the ai projects that we have done."
- Given in the site session's chat the same day: "we can mention admin
  panel and how we have integrated and architecture behind it, the
  fairphone work should be kept private as well as rust crypto store."
- Added by the owner the same day in the coordinating session's chat,
  relayed: "also the homelab section as well, we need portfolio to be
  clean percise minimalistic but also full of useful infromation."
- Chosen by the owner in the site session's chat the same day, after a
  prototype of `/projects/platform` was shown: every project page uses
  that layout (R-077); the terminal look stays with its decoration
  trimmed (R-078); the About section stays.
- Asked by the owner in the site session's chat the same day: "why is
  the ai portfolio first? We should somehow organize this properly,
  analyze what would be the best for other recruiters what order it
  should be and how should we actually structure our portfolio and cv as
  well?" The site session proposed the order below and the CV's
  structure; the owner added: "for cv we want to keep 1 page max pdf",
  and "we should also have the list of projects that we have selected in
  the projects section".
- Changes: R-001, R-002, R-003, R-004, R-008, R-016, R-017, R-018,
  R-025. Adds R-070 to R-079. Design: ADR-0007 and the sections named at the end.
  Slices 2 and 3 are unchanged.

### What changes for a visitor

The home page becomes, in order: the hero, Selected work, Experience,
About, Contact. The hero comes first because a visitor first needs to
know who the owner is and which roles he wants; Selected work then shows
the proof; Experience shows the production work, the strongest evidence
while the portfolio's projects are still in build. The separate AI
portfolio block goes: one sentence of it opens Selected work. The
sections "Skills" (`#capabilities`), "How I work with AI" (`#ai`) and
"Home lab" (`#homelab`) are removed. The full list of every project is
`/projects`. The
"Work" section (`#work`) becomes **Projects**: every project the owner
has built and may show, in two groups.

| Group | Projects | Page |
| --- | --- | --- |
| Built spec-first in the portfolio workspace | platform, evals, site, ask-boris, odoo-copilot, doc-intake, incident-agent | `/projects/<project>`, as today: status, documents, diagrams, eval results when they exist |
| Other projects | cross-shop, website-scraper (Insightify), Message-Queue, fp-arena (Arena), MindLockr, PGPKeyTypeDetector | `/projects/<slug>`: the repository's README and its listed documents at the pinned commit, with their diagrams |
| | Tokos admin panel (freelance, 2024) | `/projects/tokos-admin-panel`: from the owner's profile and the owner's own written answers only |
| | e-commerce platform (`toy_store`), Rootkit, SnapSyncAi | a card as today, with no architecture page (proposed, OQ-044) |

Left out, at the owner's word: the Fairphone work (it stays only as the
employer under Experience, as today; OQ-049) and the e-commerce store
with crypto payments (`rust-store`), whose card is removed.

Each "other project" page shows what its own repository says: the five
READMEs ask-boris had rewritten on 2026-12-07 each have "What it is",
"How it works" (with a Mermaid diagram), "Design decisions", "Running it"
and "Scaling and next steps". The site writes nothing about a project
that its sources do not say.

### Changed requirements

**R-001: Existing pages stay** (changed)

- Requirement: The site shall keep serving `/`, `/resume` and the CV file
  at their addresses, and the home page's sections hero, Selected work
  (`#work`), Experience, About and Contact.
- Acceptance:
  - Given the three addresses, when each is requested, then each answers.
  - Given the home page, when it is read, then those sections are present
    and `#capabilities`, `#ai` and `#homelab` are not.
  - Given `/resume` and the CV file, when they are read, then they follow
    R-079.

**R-002: Home page leads with who the owner is** (changed)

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

**Selected work** (part of R-003, changed)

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

**R-003: Projects list** (changed)

- Requirement: The site shall list every project of R-070 at `/projects`
  and in the home page's Projects section, each with its one-sentence
  purpose, in the two groups of R-070; a workspace project also with its
  phase.
- Acceptance: as before for the seven workspace projects; given an other
  project, when the list is read, then it shows the project's name, its
  purpose and a link to its page when it has one.

**R-004: A page for every project** (changed)

- Requirement: The site shall have a page for each workspace project and
  for each project of R-071 and R-073.

**R-008: A part appears only when it exists** (changed)

- Adds: Given an other project, when its page is read, then it has no
  status, eval or demo part.

**R-016: Navigation reaches every new page** (changed)

- Adds: the top bar's tabs `skills`, `ai` and `lab` and the keyboard
  chords `g s`, `g a` and `g l` are removed; so are the shell entries of
  the removed sections (R-078). Every remaining address, tab and chord
  works as before.

**R-017: Addresses are fixed** (changed)

- Adds: an other project's page is `/projects/<slug>`, where the slug is
  the repository's name in lower case (`message-queue`,
  `pgpkeytypedetector`); its listed documents are
  `/projects/<slug>/docs/<path, lower case, without ".md">`; the Tokos page
  is `/projects/tokos-admin-panel`. A slug never equals a workspace
  project's name; the build fails if it would.
- The anchors `/#capabilities`, `/#ai` and `/#homelab` stop existing.
  `/` still answers.

**R-018: The sitemap lists every page** (changed)

- Adds the pages of R-071 and R-073.

**R-025: An accessibility fault blocks the deploy** (changed)

- Adds two page kinds to the check: an other project's page, and the
  Tokos page.

### New requirements

**R-070: The projects shown**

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

**R-071: An architecture page for each other repository**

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

**R-072: Source and version of an other project's page**

- Requirement: An other project's page and each of its document pages
  shall name the repository and the first seven characters of the pinned
  commit, and link to the file on GitHub at that commit and to the
  repository.
- Verified by: test

**R-073: The Tokos admin panel page**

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

**R-074: One list of other repositories**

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

**R-075: Diagrams of other projects are drawn**

- Requirement: A Mermaid block in an other project's README or document
  shall be drawn as R-012 draws one; a block that cannot be drawn stays
  as text.
- Verified by: test

**R-076: Nothing private on a project page**

- Requirement: No page or card of the site shall show code, data,
  schemas or internal architecture of Fairphone or of Tokos, or anything
  about the owner's home equipment or network.
- Verified by: the owner's review; a test that the strings the owner
  lists in the site repository's `CONTENT_REVIEW.md` as private appear on
  no page.

**R-077: A project page leads with the idea and the architecture**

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

**R-078: Clean and precise, checked**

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

**R-079: The CV is one page**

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

### What it does to the rest

- **Addresses and citations.** Every existing address keeps answering.
  Only the two anchors go. ask-boris cites pages of the site by address
  (C-006, rule C006-10; C-014, which has no file yet) and has no reader
  for the site's pages yet (ask-boris OQ-017 (c)), so no citation in use
  breaks. The new pages repeat text ask-boris already indexes from the
  repositories themselves; C-014 should say ask-boris need not read them
  (P-017).
- **Slice 2 (eval pages)** is unchanged: eval parts attach to the seven
  workspace project pages once results exist, and still wait on a passing
  ask-boris result (SQ-019). Other projects have no eval part.
- **Slice 3** is unchanged.
- **Proposed here, approved with S-2:** card-only for e-commerce platform,
  Rootkit and SnapSyncAi (OQ-044); ask-boris's pins as the version
  (OQ-045); the home page order of R-002 and the CV's structure of R-079,
  proposed by the site session on 2026-12-07.

### Design changes, with S-2

- **ADR-0007** (Proposed): the other repositories are fetched at
  ask-boris's pins when the site builds.
- **fetch-workspace** also reads `ask-boris/sources/sources.yaml` from
  the fetched workspace and fetches each `other_repository` entry with
  Git at its commit into `.workspace/repos/<name>/`, keeping only files
  that match its `include` patterns. Public repositories, no key.
- **lib/workspace** gains `repositories` (the list, slugs, files) and
  reuses `documents`' rendering for README pages; links between a
  repository's files are rewritten as R-013 does, to the repository on
  GitHub when the target is not one of its listed files.
- **Pages**: `/projects/[project]` serves both kinds; the Tokos page is a
  data file in the site repository (`data/tokos.ts`), with its Mermaid
  diagram, recorded in `CONTENT_REVIEW.md`.
- **Home**: `sections/Work.tsx` becomes the two-group project list from
  the same data as `/projects`; `sections/Capabilities.tsx`,
  `sections/AiWorkflow.tsx` and `sections/HomeLab.tsx` are deleted with
  their data, tabs, chords and shell entries; the decoration of R-078 is
  removed from the shared components (`Prompt`, `Buffer`'s gutter,
  `StatusLine`, `SectionHeader`).
- **Project pages**: `lib/workspace/overview.ts` takes each part of R-077
  from its document (a section by its heading, the Mermaid blocks of the
  design, each decision record's first sentence); a prototype of it was
  shown to the owner on 2026-12-07 and is not merged.
- **Tests**: a second fixture of two small repositories with a pin file
  in the fixture workspace; every new requirement's test runs on it.
- **CV**: `/resume` is rebuilt in the order of R-079 from the same data
  as the home page; the PDF is regenerated, and a test counts its pages.
- **Tasks**: T-29 fetch and list the repositories; T-30 the project page
  layout of R-077 for workspace projects; T-31 repository pages; T-32
  Tokos page; T-33 home order, navigation and the trimming of R-078; T-34
  the CV of R-079, once the owner has given the role line (OQ-050); T-35
  accessibility and the privacy check. One pull request each, in that order, each with its own
  passing checks.

## S-3: the Tokos page's text and diagram are the owner's

- Status: Approved 2026-12-07, by the owner in the site session's chat
  ("Approve S-3"); applied to SPEC.md the same day
- Why: R-073 asked for "a diagram of the parts those two name", which
  broke R-078 rule 6 (every diagram from a named source); found in the
  coordinating session's review of S-2 (OQ-053).
- Changes: R-073.

**R-073: The Tokos admin panel page** (changed)

- Requirement: The site shall have a page for the Tokos admin panel whose
  text and diagram are the owner's approved text, recorded in the site
  repository's `CONTENT_REVIEW.md` with its origin, and nothing else.
- Acceptance:
  - Given the page, when it is read, then its text and diagram are those
    of the recorded text.
  - Given the page, when it is read, then it names no client, partner,
    person or account, links no repository of Tokos, and shows no code,
    data, schema, address or key.
- Verified by: test, and the owner's approval of the text

## S-4: every project in Work, grouped by category

- Status: Approved 2026-12-07, by the owner in the site session's chat
  ("Approve this grouping"), after asking: "set tokos to be in projects
  section under work ... All of the projects should be under work we
  should just create a seperation of that work you understand?
  Seperation between AI systems web and etc... like categories"
- Changes: R-002, the "Selected work" part of R-003, R-078 rules 1 and 2.
  Resolves OQ-051 (no fourth card is needed).

**Work** (replaces "Selected work" under R-003)

- Requirement: The home page's Work section (`#work`) shall show every
  project of R-070 exactly once, as a card, grouped under these
  headings in this order:

  | Category | Projects |
  | --- | --- |
  | AI systems | ask-boris, evals, odoo-copilot, doc-intake, incident-agent, Insightify (website-scraper), SnapSyncAi |
  | Web | site, Tokos admin panel, e-commerce platform (toy_store), cross-shop, Arena (fp-arena), Rootkit |
  | Backend and infrastructure | platform, Message-Queue |
  | Systems (C and C++, Go) | HTTP-Proxy, Password-Manager, micro-http-server, Server-Client-Communication, MindLockr, PGPKeyTypeDetector |

  A pinned repository not yet pinned is left out until it is (R-074). A
  project added later goes into one category by a change the owner
  approves. Insightify and website-scraper are one project: the card is
  "Insightify (website-scraper)" and links to website-scraper's page.
- Acceptance:
  - Given the home page, when Work is read, then the four headings are
    present in that order and every project shown is under exactly one.
  - Given the Tokos admin panel, when Work is read, then its card is
    under Web and links to its page.
  - Given `/projects`, when it is read, then it shows the same
    categories.
- Verified by: test

**R-002** (changed): the home page's order is the hero, Work, Experience,
About, Contact.

**R-078 rules 1 and 2** (changed):

1. The home page has exactly these sections, in this order: the hero,
   Work, Experience, About, Contact; Work is grouped as above.
2. A project card holds its name, its one-sentence purpose, the phase
   (workspace project) or the period (other project), and links to its
   page, repository and demo where they exist. No bullet list and no
   list of technologies on a card.


## S-5: aimed at systems and networking roles

- Status: Approved 2026-12-07, by the owner in the site session's chat
  ("Approve S-5"), after the owner's request in the same chat: "okay we want to aim for systems/networking and some
  cpp/rust positions. in CV and portfolio updates please". The owner chose
  each point below from options in the same chat (OQ-054).
- Changes: the role line of R-002 (OQ-050's answer), R-079's selected
  projects, S-4's category order and its rule for repositories not yet
  pinned, and the card-only projects of R-070.

**Role line** (replaces OQ-050's wording in R-002 and R-079): "Software
Engineer · systems, networking and backend", then "For systems,
networking, C++ and Rust roles · also backend, full-stack and AI
engineering". The hero and the CV's headline carry it, as before.

**R-079, Selected projects** (changed): Password-Manager, HTTP-Proxy,
platform and ask-boris, in that order, one line each with its link; a
workspace project also with its true phase. Then at most one other. The
rest of R-079 is unchanged (one A4 page; the section order; sources in
`CONTENT_REVIEW.md`).

- Acceptance (added): given `/resume`, when Selected projects is read,
  then the first four are those, in that order.

**Rust**: no project backs it yet. The owner's only Rust work, the crypto
store, stays private (R-070), so Rust appears in the skills only, until a
public Rust project exists.

**S-4, Work** (changed): the categories, in this order: Systems and
networking (C, C++, Go); Backend and infrastructure; Web; AI systems.
Their projects are unchanged.

**R-070 and S-4, a repository not yet pinned** (changed): HTTP-Proxy,
Password-Manager, micro-http-server and Server-Client-Communication show
in Work before ask-boris pins them (P-019), as card-only projects: the
first sentence of the README's "What it is", quoted, and a link to the
repository, no page. Once pinned, each gets its page by R-071.

- Acceptance: given the home page, when Work is read, then the four
  headings are in the order above, and the first category holds those
  four repositories, each linking its repository.
- Verified by: test

## S-6: diagrams open full-window, to zoom and drag

- Status: Approved 2026-12-08, by the owner in the site session's chat:
  "the users should be able to click on the diagrams and to open like a
  dialog you understand like a separate window where users can zoom drag
  and etc...". Raised by the owner in the coordinating session the same
  day: "some diagrams are not really visible on the porfolio properly
  ... when they are big diagrams they are small in viewports."
- Found: drawn diagrams are shrunk to the text column. On the real build
  of 2026-12-08, 33 of the 42 diagrams had text of 4 to 10 px on a
  1440 px desktop, and all 42 had text of 1.5 to 4 px on a 375 px
  phone (the pages of platform, evals, ask-boris, site, `/system` and
  Tokos, and their design documents).
- Adds: R-080. Changes nothing else; R-012 and R-019 hold as written.

**R-080: A diagram opens full-window**

- Requirement: Every drawn diagram shall open, by a click or from the
  keyboard, in a view that fills the window, where it can be zoomed in
  and out, moved by dragging, and fitted to the window, and which closes
  back to the page.
- Why: the owner's request above; a large diagram is unreadable at the
  width of the text column.
- Acceptance:
  - Given a page with a drawn diagram, when the diagram is clicked, or
    focused and Enter is pressed, then a view filling the window shows
    it, fitted to the window.
  - Given the open view, when zoom in or zoom out is used (a button, the
    wheel, a pinch, or a key), then the diagram's scale changes; when it
    is dragged, then it moves by the distance dragged; when Fit is used,
    then it returns to the fitted scale.
  - Given the open view, when Escape or Close is used, then the view
    closes, the diagram is back on the page, and the focus is on it.
  - Given the open view, when the accessibility check of R-025 runs,
    then it finds no fault.
  - Given a 360 px wide window, when the view opens, then the diagram
    fits the width of the window.
- Verified by: test

**Design**: the viewer is the site's own code, with no new library: the
diagram's own drawing moves into a modal dialog and back, so no page
holds two copies. Without scripts nothing is drawn and the source text
shows (R-019). Task T-36, built in `bok1c4/prtf` pull request 46.

## S-7: a project's disclosures stand beside its eval results

- Status: Approved 2026-12-08, by the owner in the site session's chat
  ("Approve S-7"), after choosing the approach there from three options:
  the project keeps its disclosures in a file of its own, and the site
  shows that file.
- Why: the owner's standing rule, relayed by the coordinating session on
  2026-12-08: every relaxation of an eval and every change made after a
  failed run is disclosed, so a reader can judge the numbers. For
  `ask-boris` these are: retrieval and citations checked by document, not
  by passage (S-53, S-54); answer cases e2-01, e2-04, e2-06 and e2-08
  widened after failed runs; the model's reasoning off and temperature 0
  for labelled calls (C-009 1.1 and 1.2); and seven retrieval or
  answering changes made after reading the same 55 cases (S-47, S-53,
  S-55, S-57, S-61, S-62, S-63). The site's spec has no requirement for
  them, and C-010 carries no such field.
- Adds: R-081. Depends on P-021 (the file's path as an interface between
  each project and the site, root rule 2).

**R-081: Disclosures beside the results**

- Requirement: When `<project>/evals/DISCLOSURES.md` exists in the
  workspace at the built commit, the project's eval page shall show it
  whole, before the history, with a link to its source; and every run page
  of that project shall link to it before its scores. When the file does
  not exist, neither page says anything about disclosures.
- Why: as above. The text is the project's own, because only the project
  knows what it changed and when; the site writes none of it.
- Acceptance:
  - Given a project whose `evals/DISCLOSURES.md` exists, when its eval
    page is read, then every heading, list item and paragraph of the file
    is present, in order, before the first run of the history.
  - Given the same project, when any of its run pages is read, then a
    link to the disclosures stands before the first score.
  - Given a project without the file, when its eval page is read, then it
    has no disclosures heading and no text about disclosures.
- Verified by: test

## S-8: the eval link stands in a project page's first part

- Status: Approved 2026-12-08, by the owner in the site session's chat
  ("Approve S-8"), from OQ-056. The coordinating session had no objection.
- Why: R-028 asks a project's page to link to its eval page, and R-008 has
  that part appear only when the project has a list of results. R-077, from
  S-2, lists a project page's parts and allows no other (R-078 rule 3), and
  has no eval part, so as written the two contradict each other. The site
  already puts the link in the first part, beside the phase
  (`bok1c4/prtf` pull request 48, merged 2026-12-08); this amendment says
  so in R-077, so the spec matches what is built.
- Changes: R-077's table, its first row. Nothing else; R-008 and R-028 hold
  as written.

**R-077, first row of the table** (changed):

| Part | Workspace project | Other repository | Tokos |
| --- | --- | --- | --- |
| Name, one-sentence purpose, phase, and a link to its eval results when the project has a list of results (R-008, R-028) | README table, STATUS.md (phase; the gate table folded); the results root (C-010) | profile | profile |

- Acceptance (added to R-077):
  - Given a project with a list of results, when its page is read, then
    the first part links to `/projects/<project>/evals`, and the page has
    no other part than the six of R-077.
  - Given a project without one, when its page is read, then the first
    part has no such link (R-008).
- Verified by: test (`tests/build/eval-history.test.ts` already checks
  both in the site's repository).

## S-9: a run that did not finish shows no score, and its own reason as written

- Status: Approved 2026-12-08, by the owner in the site session's chat
  ("Approve S-9"), from OQ-055.
- Why: R-030 says a run that did not finish is shown "with no count of
  cases", and its acceptance that neither page "shows a number of cases".
  C010-10 lets such a result carry `reason_detail`, a sentence `evals`
  writes, and the contract's own example says "The development share of
  the daily allowance was spent after 6 of 20 cases." That is how far the
  run got, not a score. What C010-16 forbids is a total for a run that did
  not finish. Read literally, R-030 would have the site leave out the
  provider's explanation of why the run stopped. The run page shows the
  sentence (`bok1c4/prtf` pull request 49, merged 2026-12-08), and its
  test checks that no score appears.
- Changes: R-030's requirement and its first acceptance criterion; adds one
  criterion. Nothing else.

**R-030** (changed):

- Requirement: A run whose verdict is `did_not_finish` shall be shown with
  its reason in words and with no score, anywhere on the site: no number
  of cases passed, and no requirement's count against its threshold. The
  result's own `reason_detail` (C010-10) is shown as written on the run's
  page, even when it says how far the run got.
- Acceptance:
  - Given a run with the reason `limit_reached`, when the history and the
    run's page are read, then both say that the day's free allowance ran
    out during the run, and neither shows a score.
  - Given a reason the site does not know, when the run is shown, then it
    says "did not finish" followed by the reason's text (C010-10).
  - Given a result whose `reason_detail` says "after 6 of 20 cases", when
    the run's page is read, then that sentence is shown as written, and
    no score is.
- Verified by: test. `tests/build/run-page.test.ts` in the site's
  repository checks all three; the third since `bok1c4/prtf` pull
  request 54.

## S-10: an other repository's page shows R-077's parts, and its README whole on a page of its own

- Status: Approved 2026-12-09, by the owner in the site session's chat
  ("Approve S-10"), from OQ-058, with the owner's two answers given there
  the same day ("Parts, README linked"; "README's first sentence").
- Why: R-071 says an other repository's page shows its README whole; R-077,
  from the same amendment S-2, says a project page shows only its six parts,
  each taken from a named section of the README, and R-078 rule 3 allows it
  nothing else. Both cannot hold on one page. R-077 also takes the
  one-sentence purpose of an other repository from ask-boris's profile, and
  the profile names six of the ten pinned repositories but not HTTP-Proxy,
  Password-Manager, micro-http-server or Server-Client-Communication, so
  their pages would open with no purpose.
- Changes: R-071's requirement and its first criterion; the "Other
  repository" column of R-077's table; adds one criterion to each. R-072
  to R-076 and the workspace and Tokos columns hold as written.

**R-071** (changed):

- Requirement: For each repository of R-074, the site shall have a project
  page with the parts of R-077, and a page of its own for each listed file:
  the README whole at `/projects/<slug>/docs/readme`, and each other listed
  document at its address (R-017).
- Acceptance:
  - Given a pinned repository, when its README's page is read, then every
    heading, list item, table cell and code line of its README at that
    commit is present in order (as R-010).
  - Given a pinned repository, when its project page is read, then its
    Documents part links the README's page first.
  - The criteria on cross-shop's other files and on raw HTML hold as
    written.

**R-077, the "Other repository" column** (changed):

| Part | Other repository |
| --- | --- |
| Name, one-sentence purpose | the first sentence of the README's "What it is"; with no such section, of the README's first section after its title |
| What it is | README "What it is" |
| Architecture | the README's diagrams: the first drawn, the others behind one toggle, as for a workspace project |
| How it was built | README "How it works", without its diagrams, which are under Architecture |
| Key decisions | README "Design decisions" |
| Documents | the README's page first, then every other listed file, folded |

- Acceptance (added to R-077):
  - Given HTTP-Proxy, when its project page is read, then its first part
    holds the first sentence of its README's "What it is", and its card in
    Work holds the same sentence.
  - Given PGPKeyTypeDetector, whose README has no "What it is", when its
    project page is read, then it shows the name, the first sentence of
    its "Overview", and the Documents part, and nothing else.
- Verified by: test.

## S-11: the toy store, SnapSyncAi and Insightify get pages; Insightify is one project of three repositories

- Status: Approved 2026-12-09, by the owner in the site session's chat
  ("Approve S-11"), from OQ-059.
- Asked: by the owner in the site session's chat on 2026-12-09: "we also need for toy store as well"; then, naming SnapSyncAi
  (`bok1c4/SnapSyncAi`) and Insightify (`bok1c4/Insightify`, `bok1c4/website-scraper`, `bok1c4/Message-Queue`):
  "i think the message queue is for that insightify". Chosen by the owner the same day: "Make both public" (SnapSyncAi and
  Insightify, private until then) and "One project, three repos" for Insightify.
- Found: Insightify's frontend opens a WebSocket to website-scraper's `/analysis/ws`, and Message-Queue's jobs run on the
  same PostgreSQL schema as the frontend (`User`, `Improvement`, `Plan`, `Card`). Before publication, both histories were
  scanned for keys and personal data and cleaned at the owner's word the same day (OQ-059).
- Changes: R-070's list of card-only projects; S-4's Work section, for a project of several repositories; R-077's first
  part on those repositories' pages. R-071 to R-076 hold as written.

**R-070** (changed):

- Requirement: The projects shown shall be the seven workspace projects; the repositories of kind `other_repository` in
  ask-boris's pin file (R-074); the Tokos admin panel; and the card-only project Rootkit. No other.
- The e-commerce platform (`toy_store`), SnapSyncAi and Insightify's frontend show in Work before ask-boris pins them, as
  card-only projects with the sentence the site has today, as S-5 says of a repository not yet pinned; once pinned, each
  gets its page by R-071.
- Acceptance (changed): given the built site, when its projects are listed, then exactly those appear.

**S-4, a project of several repositories** (added):

- Insightify is one project of three repositories: `Insightify` (its web application), `website-scraper` and
  `Message-Queue`. Work shows it once, under AI systems, as one card named Insightify, whose sentence is the first
  sentence of the Insightify README's "What it is", with a link to each of the three repositories' pages (each of which
  is pinned). Message-Queue's own card under Backend and infrastructure goes.
- Acceptance: given the home page, when Work is read, then one card named Insightify links the pages of the three
  repositories that are pinned, and no other card names website-scraper or Message-Queue.

**R-077, first part, for a repository of a project of several** (added):

- The first part also says which project the repository is part of, and links the pages of the project's other pinned
  repositories.
- Acceptance: given website-scraper's page, when its first part is read, then it names Insightify and links the pages of
  Insightify and Message-Queue, where they are pinned.
- Verified by: test.

## S-12: the Ask page shows how long the visitor has waited, and holds a question sent while the service wakes

- Status: Approved 2026-12-09, by the owner in the site session's chat ("Approve S-12"), from OQ-060. Slice 3, which
  builds it, starts only at the owner's word.
- Asked: the owner, in the coordinating session's chat on 2026-12-09, whether the "Ask" page should show interactively
  that `ask-boris` is waking up; the coordinating session showed a mockup of six states and passed three suggestions to
  this session at the owner's word ("Yes, pass them to site"). R-049, R-050, R-055 and R-056 already require the states;
  this amendment adds what they leave open.
- Weighed:
  - A bar that runs toward 60 seconds is left out. C-006's 60 seconds (C006-8) is how long the service may take to
    answer a question, not how long it takes to wake; the only wake time measured on Railway is about 1.2 seconds, for
    `platform`'s small Go sample (ask-boris OQ-023), and `ask-boris`'s own is being measured (P-007, point 6). A bar
    toward 60 would tell a visitor to expect a minute when the wait is likely a few seconds. The elapsed seconds are
    true whatever the wake time is. A bar can be proposed once the wake time is measured and published.
  - R-078: the counter and the line say whether the page is stuck or the service is starting, which a visitor cannot
    otherwise tell. Both go once the wait ends.
  - Accessibility: a number that changes every second is not announced; only the change of state is (R-025, R-062).
- Changes: R-050's requirement, and one criterion added to it; adds R-082. R-049, R-055 and R-056 hold as written.

**R-050** (changed):

- Requirement: The page shall show "waking up" from the ready check until it is answered, and "working" from sending
  a question until its result arrives, each with the whole seconds waited so far, and shall not accept a second question
  while one is waiting or being answered. While it shows "waking up", it shall also say in one line why: that the
  service sleeps when nobody is asking.
- Acceptance (the two criteria of R-050 hold; added):
  - Given a ready check that takes 5 seconds, when the page is watched, then beside "waking up" it shows the seconds
    waited, counting from 0 to 5, and the line saying the service sleeps when nobody is asking; when the check
    answers, both go.
  - Given a question that takes 8 seconds, when the page is watched, then beside "working" it shows the seconds waited.
  - Given either state, when the page's live region is read by a screen reader, then it announces the change of state
    ("waking up", "working", the result) and not each second.
  - Given either state, when the page's requests are read, then the counter sent nothing (R-055).

**R-082: A question sent while the service wakes is held, then sent once**

- Requirement: While the page shows "waking up", the visitor shall be able to type and send a question. The page shall
  hold that question and send it once, when the ready check answers ready, and shall show "working" from then. If the
  ready check answers anything else or 75 seconds pass, the page shall show R-056's message and send nothing; the
  question stays in the field, so the visitor can send it anyway (R-056).
- Why: the visitor need not watch the service wake before asking; asked with S-12.
- Acceptance:
  - Given a ready check that takes 5 seconds and a question sent after 2, when the requests are read, then the question
    was sent once, after the ready check answered, and the page showed "waking up" until then and "working" after.
  - Given a question held while waking, when the visitor presses send again, then nothing more is held or sent (R-050).
  - Given a ready check that fails, or none answered within 75 seconds, with a question held, when the requests are
    read, then the question was not sent, the page shows R-056's message, and the question is still in the field.
  - Given that message, when the visitor sends the question, then it is sent once (R-056).
- Verified by: test, against the fake service, with a controlled clock.

## S-13: the link to the "Ask" page stands in ask-boris's first part

- Status: Approved 2026-12-09, by the owner in the site session's chat ("Approve S-13"), from OQ-061.
- Why: R-008 asks `ask-boris`'s page, once slice 3 is live, for a demo part that links to `/ask`. R-077 lets a project
  page hold only its six parts, and R-078 rule 3 nothing else, so as written the two contradict each other, as R-028
  and R-077 did before S-8. S-8 settled that by placing the eval link in the first part, beside the phase; this places
  the demo link there too, so the spec says where it is before it is built (`bok1c4/prtf` pull request 62 leaves it
  out until then).
- Changes: R-077's first row, once more. R-008 holds as written: its demo part is this link.

**R-077, first row of the table** (changed):

| Part | Workspace project | Other repository | Tokos |
| --- | --- | --- | --- |
| Name, one-sentence purpose, phase, a link to its eval results when the project has a list of results (R-008, R-028), and a link to its demo when it has one on the site (R-008) | README table, STATUS.md (phase; the gate table folded); the results root (C-010); the site's own pages | profile | profile |

- Acceptance (added to R-077):
  - Given `ask-boris`, when its page is read, then the first part links to `/ask`, and the page has no other part than
    the six of R-077.
  - Given any other project, when its page is read, then it has no such link (R-008).

## S-14: the site reads C-006 at version 1.0

- Status: Approved 2026-12-09, by the owner in the site session's chat ("Approve S-14"), from OQ-062.
- Why: `ask-boris` asks the site to agree to C-006 version 1.0, which the owner approved in `ask-boris`'s chat on
  2026-12-09 ("Approve C-006 1.0"). C-006's "Versioning" said the contract becomes `1.0` with the service's first
  production deploy, which happened on 2026-12-09. No rule changes its meaning: a page that met 0.6 meets 1.0, and the
  path stays `/v1`. The site agreed to 0.6 by amendment S-1, approved by the owner, so its agreement to 1.0 is put to
  the owner the same way.
- What 1.0 settles for the site: its last open point on C-006, waiting times (point 6 below). C006-4 now gives the
  wake time measured in production on 2026-12-09: the ready check took about 4 seconds on a sleeping service (3.79,
  twice) and under 0.2 seconds awake; a question sent to a sleeping service was answered in about 17 seconds, waking
  included. R-056's 75 seconds hold: waking takes about 4 of the 15 seconds they leave beyond C-006's 60. These are
  readings, not limits.
- Changes: the C-006 row under "Interfaces" and the heading and point 6 of "The site's agreement to C-006". No
  requirement changes; R-056 keeps its 75 seconds.

**Interfaces, the C-006 row** (changed): "Active since 2026-12-06; read at version 1.0 (S-14)".

**The site's agreement to C-006** (changed): it is to version 1.0. Point 6, waiting times, is settled by version 1.0's
C006-4; the other six points stay settled as written.

## S-15: the home page tells a visitor that the agent exists

- Status: Approved 2026-12-09, by the owner in the site session's chat ("Approve S-15"), with the proposed wording,
  from OQ-063.
- Asked: the owner, in the coordinating session's chat on 2026-12-09, relayed: "make sure to spin up in other session
  that we want actually on the bok1c4.com to not only have the reference of ask in navbar but also for visitors to let
  them know that agent exists." Chosen by the owner in the site session's chat the same day, from three forms: "Hero
  line + card link" (not a line on the hero alone, and not a block on every page, which R-078 argues against).
- Found: R-002 (as S-2 changed it) already asks that once slice 3 is live, the hero links to `/ask`. Slice 3 went live
  on 2026-12-09 without that link, so the site does not meet R-002 today; this amendment says what the link carries.
- Changes: R-002's criterion on `/ask`; R-078 rule 2's demo link, for ask-boris's card. Adds nothing else to the home
  page. Platform's stage 1 advice stands: no chat widget on every page; asking stays its own page.

**R-002, the hero's link to `/ask`** (changed):

- The hero holds, after the highlights and before the buttons, one line that says an agent answers questions about the
  owner's work and what a visitor should know before asking, with a link to `/ask` among the hero's buttons. The
  wording, approved by the owner:

  > Ask an agent about my work: it answers from my public repositories and documents, with citations. In English,
  > 10 questions a day, and nothing is kept.

  The last clause follows R-043; if the owner decides questions and answers are logged (asked of `ask-boris` on
  2026-12-09), this line and R-043 change together.
- The line and the link are static: opening the home page sends nothing to the service and wakes nothing (R-049,
  R-055). The button has the shortcut `a`, as the chord `g a` does.
- Acceptance:
  - Given the home page, when the hero is read, then it holds that line and a link to `/ask`.
  - Given the home page opened and left, when its requests are read, then none went to the service.

**R-078 rule 2, ask-boris's card** (made explicit): ask-boris's card in Work has a demo, the "Ask" page, so it links
to `/ask` beside its page, as the rule allows for a demo; no other card changes.

- Acceptance: given Work, when ask-boris's card is read, then it links to `/ask`; no other card does.
- Verified by: test.

## S-16: the site reads C-006 at version 1.1, and says what the question log keeps

- Status: Approved 2026-12-09, by the owner in the site session's chat ("Approve S-16"), with the proposed wording, from
  OQ-064.
- Why: `ask-boris` will keep a short log of questions and answers, which the owner approved in `ask-boris`'s chat
  ("Approve S-70"; "Approve both"; its S-70, workspace pull request 318). C-006 version 1.1 says so: C006-12 is
  rewritten (the service keeps, for 14 days, each question as typed, its rewritten form, the result with its text and
  cited links, and the hour; no address, no hash of one, no earlier turn's text, nothing that identifies the visitor;
  only the owner reads it), and a new C006-15 requires the page to say what is kept before a visitor's first question.
  `ask-boris` switches the log on only after the site says its page does. No request, field, result or status
  changes, and the path stays `/v1`. Three places of the site say today that nothing is kept: R-022 (`/privacy`),
  R-043 (the "Ask" page), and the hero's line of S-15. Each would become untrue once the log is on.
- Changes: the C-006 row under "Interfaces" and the agreement's version; R-022; R-043; the hero's line of S-15. R-048
  holds: the page itself still keeps the conversation only in its memory. R-065 holds: the site sends no question or
  answer text anywhere but to the service.
- Order (C006-15): the site ships these pages and tells `ask-boris`; only then may the owner switch the log on. Until
  then the pages say more is kept than is, which is the safe direction.

**Interfaces, the C-006 row** (changed): "read at version 1.1 (S-16)". The site agrees to version 1.1.

**R-022** (changed): `/privacy` says what the site counts about a visit; that the conversation lives only in the
visitor's browser; and, as C006-12 and C006-15 give it, what the service keeps of a question, for how long, why, that
no address is kept, and how to have a question deleted. Text for `/privacy`, approved by the owner. The words on the rewritten question were added at the owner's word on
2026-12-09 ("Add the line"), after C-006 1.1's fixes (ask-boris S-72) said the rewritten form may repeat words of
earlier turns:

> **Questions to ask-boris.** The service that answers keeps each question and its answer for 14 days, so Boris can
> check the answers are right, sometimes with the help of an AI assistant. It keeps the question as you typed it, the
> question rewritten for searching (which may repeat words of your earlier questions in the same conversation), the
> answer and its sources, and the hour, and nothing that identifies you: not your address, nor anything derived from
> it. After 14 days they are deleted. To have one deleted sooner, write through the contact page with roughly what you
> asked and when. The site itself sends your questions nowhere else.

**R-043** (changed): the "Ask" page states, before any question, the daily limit, that answers are in English, what is
kept as C006-15 gives it, and links to the eval results and to `/privacy`. "that the conversation is not kept"
becomes, for the owner's approval:

> Questions and answers are kept for 14 days so Boris can check the answers are right, sometimes with the help of an
> AI assistant. Your address is not kept. Please don't include personal details. To have a question deleted, write
> through the contact page with roughly what you asked and when.

**The hero's line (S-15)** (changed): it no longer ends "and nothing is kept"; what is kept is said on the "Ask" page
before asking and on `/privacy`. Proposed, for the owner's approval:

> Ask an agent about my work: it answers from my public repositories and documents, with citations. In English, 10
> questions a day.

- Acceptance:
  - Given `/ask`, when it is read before any question, then it holds the R-043 text above, and no sentence saying that
    nothing is kept.
  - Given `/privacy`, when it is read, then it holds the R-022 text above.
  - Given the home page, when the hero is read, then its line is the one above.
  - Given any page of the site, when it is read, then none says questions or answers are not kept or not stored.
- Verified by: test.
- Not legal advice, as `ask-boris`'s draft notes: visitors from the EU bring the GDPR, and whether `/privacy` needs more
  (a named controller, for one) is the owner's to check.

## S-17: five CVs, the AI one at `/resume`; the hero follows it

- Status: Approved 2026-12-09, by the owner in the site session's chat ("Approve S-17"), with the proposed second
  line, from OQ-065.
- Asked: by the owner in the CV-rework session's chat on 2026-12-09, relayed: "okay we should update the cv's on
  bok1c4.com", then, choosing what the site serves, "AI first, all five (Recommended)": `/resume` shows the AI and
  forward deployed version, and all five (AI, systems, backend, full stack, web) are offered as PDF downloads. The five
  texts, as the owner accepted them that day, and their sources are recorded in the site repository's
  `CONTENT_REVIEW.md`. Chosen by the owner in the site session's chat the same day: "Site at today's
  level" (Fairphone), "Hero follows the AI CV", "Recount at every build".
- Changes: R-079 (what `/resume` and its PDFs hold); R-002's role line (S-5), with the page title and the sharing image;
  R-018 (the new pages). S-5's order of Work, systems first, holds. R-076 holds.

**R-079** (changed):

- Requirement: The site shall offer five CVs, each the owner's accepted text of 2026-12-09, each fitting one A4 page:
  AI and forward deployed at `/resume`, and systems, backend, full stack and web at `/resume/systems`,
  `/resume/backend`, `/resume/full-stack` and `/resume/web`. `/resume` links each of the five as a PDF download, its own
  first. Each holds, in this order: the name and its headline; where and how the owner works and the site's contact
  line; Summary; Skills; Experience; Projects; Education; Languages.
- Fairphone (R-076, the owner's choice "Site at today's level"): no CV of the site states a fact about the owner's
  work at Fairphone beyond what `data/experience.ts` in the site's repository states on 2026-12-09. A sentence on how
  the owner works there, such as the owner's use of AI across the delivery loop, is not a fact about Fairphone's
  systems and may stay.
- The counts on the portfolio-workspace line are recounted at every build from the workspace copy and GitHub's public
  API: decisions and contracts as the rows of the registers in `shared/DECISIONS.md` and `shared/CONTRACTS.md`; tests as
  the test functions in the workspace's test files; merged pull requests from GitHub's public search, with no key. If
  GitHub does not answer, the build uses the last count written in the site's repository and does not fail. Each count
  is shown as written, or rounded down ("over 1,900").
- Insightify appears with "app private" and links only website-scraper and Message-Queue (S-11); SnapSyncAi appears in
  none. Nothing on any CV is in the site's private-name list (R-076's check).
- Acceptance:
  - Given each of the five PDFs, when it is opened, then it has exactly one page.
  - Given `/resume`, when it is read, then its headline is "Software Engineer · AI Engineer · Forward Deployed
    Engineer", its sections are in the order above, and it links all five PDFs.
  - Given any of the five, when its Fairphone part is read, then each statement is in today's `data/experience.ts`, or
    is about how the owner works.
  - Given a build, when the portfolio-workspace line is read, then its counts are those of the built workspace commit,
    or the last written count for pull requests when GitHub did not answer.
  - Given any statement on any CV, when the site repository's `CONTENT_REVIEW.md` is read, then its source is recorded
    there (the five texts of 2026-12-09, accepted by the owner).
- Verified by: test (page count, order, headline, links, counts, the Fairphone statements); the owner's review of the
  wording.

**R-002, the role line** (changed, from S-5): the hero, the page title and the sharing image follow the AI CV.

- Tagline: "Software Engineer · AI Engineer · Forward Deployed Engineer".
- The hero's second line, approved by the owner: "For AI engineer and forward deployed engineer roles ·
  also systems, backend and full-stack".
- Acceptance (changed): given the hero, its tagline equals `/resume`'s headline.

**R-018** (changed): the sitemap lists `/resume/systems`, `/resume/backend`, `/resume/full-stack` and `/resume/web`.

## S-18: the CVs list the workspace's projects, not the workspace; no counts line

- Status: Approved 2026-12-09, by the owner in the site session's chat ("Approve S-18"), from OQ-066.
- Asked: by the owner in the CV-rework session's chat on 2026-12-09, relayed: "instead of having the portfolio
  workspace in the cv we actually want to list the projects inside that repository, the portfolio workspace should be
  only in the link actually. We should prefer actual projects rather than university projects on the actual resume."
- What changes on the CVs:
  - AI, backend and full stack no longer have a portfolio-workspace entry. ask-boris and platform are listed by name,
    and the workspace appears only as their link.
  - The e-commerce platform (`toy_store`), rpg-campaign-manager, Rootkit and fp-arena leave the CVs.
  - Backend gains cross-shop, and its "also" line holds Password-Manager and sales-report-system. Full stack gains
    cross-shop, and its "also" line holds MindLockr. Web gains Insightify, MindLockr and cross-shop.
  - A few summary and skills words follow (Java, Stripe and Zod leave the lists where their projects left).
  - Systems is unchanged.
- Changes: R-079 as S-17 wrote it. The texts are the owner's accepted texts of 2026-12-09 with these changes, and their
  sources are recorded in the site repository's `CONTENT_REVIEW.md`. The rule on the counts and its acceptance
  criterion are removed, since no CV has a portfolio-workspace line; the owner's choice "Recount at every build" is
  superseded. Everything else in R-079 holds: five CVs, each one A4 page, the sections in order, Fairphone, Insightify
  marked "app private" and linking only its public repositories, and SnapSyncAi in none. R-002 and R-018 as S-17 has
  them hold.

**R-079** (changed from S-17):

- The CVs' texts are those the owner accepted on 2026-12-09, as changed the same day (S-18).
- The bullet on the counts is removed, and with it the acceptance criterion "Given a build, when the
  portfolio-workspace line is read, then its counts are those of the built workspace commit, …".
- Acceptance (added): given any of the five, when it is read, then it has no portfolio-workspace entry and names none
  of `toy_store`, rpg-campaign-manager, Rootkit and fp-arena.
- Verified by: test (page count, order, headline, links, the Fairphone statements, the entries above); the owner's
  review of the wording.

## S-19: the CVs name the projects in build and the hosting used; cross-shop leaves them

- Status: Approved 2026-12-09, by the owner in the site session's chat, choosing "Approve S-19", from OQ-067. cross-shop stays
  on the site: its Work card, its page and its pin (the owner: "Keep it on the site").
- Asked: by the owner in the CV-rework session's chat on 2026-12-09, relayed: hosting providers on the CV ("AWS, Azure
  at university, Vercel and others"), odoo-copilot and the projects built in parallel mentioned, and cross-shop not:
  the owner asked that the CVs not name it.
  Applies on top of S-18. The text, version by version, and its sources are recorded in the site repository's
  `CONTENT_REVIEW.md`.
- What changes on the CVs:
  - cross-shop leaves every CV, and with it Ruby from the AI CV's languages.
  - odoo-copilot is added to the AI, backend, full-stack and web CVs, marked "In build". Its folder in the workspace is
    the link.
  - The AI CV gains a line, styled like "Also on GitHub" and placed after odoo-copilot: "Next in the same workspace",
    naming doc-intake and incident-agent, each with its gate state. Backend and full stack name them inside
    odoo-copilot's entry.
  - Every CV's skills line for hosting and operations gains the providers the owner has used: Vercel, Heroku, Neon,
    Supabase, Railway, Cloudflare, Firebase, Grafana Cloud and Azure (at university), as fits each version. Systems
    changes only there.
  - Corrected the same day, before the build, at the owner's word ("We have not used AWS directly but we would be able
    to use it and properly set those up"): AWS is named only as where Vercel, Heroku, Neon and Supabase run ("all on
    AWS"), never as a skill. The AI, full-stack and backend summaries say the owner sets up their projects' hosting,
    databases and tracing and picks up a new cloud provider quickly with AI coding agents.
  - The AI CV's Fairphone line on odoo-copilot says "now in build" instead of "planned". That is about the owner's
    own project, not Fairphone's systems, so it is allowed (S-17).
- Changes: R-079 as S-17 and S-18 have it.

**R-079** (changed from S-18):

- A CV may name a project that is not live, only marked as such ("In build"), with its gate state as the project's
  `STATUS.md` gives it on 2026-12-09. When a project's state changes, its CV text changes only at the owner's word.
- A CV may hold, after its projects, a line naming the projects that come next (the AI CV's "Next in the same
  workspace"), in the style of "Also on GitHub".
- Acceptance (added):
  - Given any of the five, when it is read, then it names no cross-shop, and AWS only as where a platform runs.
  - Given any entry marked "In build", when its project's `STATUS.md` of 2026-12-09 is read, then the gate states the
    entry names are those it gives.
- Every CV still fits one A4 page; everything else in R-079 holds.

## S-20: a bilingual consulting site with a blog; the "Ask" page is withdrawn

- Status: Approved 2026-12-22, by the owner in chat ("Odobravam S-20"), with the changes to BRIEF.md named below, from
  OQ-068.
- Asked: by the owner in the session that rebuilt the site, December 2026, in Serbian; in short:
  - the home page is a short "about" and the owner's links, in English and Serbian, and "Ask Boris" goes;
  - the blog stays and grows, with interactive examples, in both languages;
  - the main CV and the home page say "Founder & Software Engineering Consultant"; the other four CVs keep the focus of
    their role; Fairphone is shown as a B2B engagement;
  - the site refers to the studio's assistant in general words, without naming it;
  - the link to the studio is disabled until the studio's site is hosted.
- Built already, before this amendment, in `bok1c4/prtf` pull request 74, which is open and not merged. That is the wrong
  order (D-008); this amendment is what lets it be reviewed against a spec. Where the two differ, the last section says
  what the pull request still has to change.
- Changes: R-001, R-002, R-003, R-016, R-017, R-018, R-019, R-020, R-022, R-062, R-067, R-070,
  R-077, R-078, R-079. Withdraws R-042 to R-058, R-065 and R-082. Adds R-083 to R-085.
- BRIEF.md: G-6 is withdrawn; G-2 no longer holds (the home page leads with consulting work and links, not with the AI
  portfolio and the "Ask" page); in G-8 the sentence on `ask-boris`'s citations goes; and the non-goal "a rebuild or
  redesign of the existing site" no longer holds.

### Withdrawn

**R-042 to R-058, R-065, R-082** (the "Ask" page). The site takes no questions and is no longer a consumer of C-006.

- `/ask` still answers, so old links work: it forwards to the studio's site once that is hosted, and to `/` until then.
  It holds no form and is not in the sitemap.
- S-13, S-15 and S-16 no longer hold where they place a link to `/ask` or a line about the agent. In R-019 and R-062 the
  criteria about the "Ask" page go; in R-020, "the example questions file".

### Changed requirements

**R-001** (changed): the site keeps serving `/`, `/resume` and the CV files at their addresses. The home page's sections
of S-2 and S-4 are no longer required.

**R-002** (changed): the home page shows the owner's name, the role line, a short text on what the owner does through
consulting, integrations and custom software, and links to the studio (R-085), the blog, the CV, GitHub, LinkedIn and
email, then the technologies used. The role line equals the headline of `/resume`.

- English: "Founder & Software Engineering Consultant". Serbian: "Osnivač studija i konsultant za razvoj softvera".
- Acceptance: given `/` and `/sr`, when each is read, then it holds these parts and its role line equals the headline of
  the CV in the same language.
- Replaces the hero of S-2, S-5, S-15 and S-17.

**R-003** (changed): `/projects` is the one list of projects. The home page has no Work section.

**R-070 and S-4's categories** (changed): the projects shown are those of R-070 as S-11 has it, each once, grouped as:
Business applications; Scripting & data processing; AI & workflow automation; Infrastructure & privacy; Web experiences &
prototypes. `ask-boris` is not among the cards. Below them, one line names it as retired and links its page.

- Why the line: its eval results were published as measured, and BRIEF.md says the site never hides a result.

**R-016** (changed): the top bar links to the blog, the CV and the same page in the other language. The footer of every
page links to `/projects`, `/system` and `/privacy`.

**R-015** (unchanged): `/system` shows how the workspace's projects fit together and links the shared documents.

**R-017 and R-018** (changed): adds `/blog`, `/blog/<slug>`, `/blog/knowledge.json` and the Serbian addresses of R-083.
`/projects/portfolio-workspace` shows the projects list, for old links. The sitemap lists every page the build made,
`ask-boris`'s included, but not `/ask`, `/projects/portfolio-workspace` or the data file.

**R-022 and R-067** (changed): `/privacy` says what the site counts about a visit, and, for as long as the service may
hold past questions, how long they were kept and how to have one deleted. A page makes requests only to the site and the
hosting's page-view counter.

**R-062** (changed): the chords are `g` followed by `h` home, `w` and `p` projects, `e` experience on the CV, `c` contact,
`r` CV, `b` blog and `d` download the CV. They keep the visitor's language and are ignored while typing.

**R-077** (changed): a project page may also hold, after its first part, "Why it exists", "Approach" and "What it showed",
and case notes, in the site's own words. Each statement has its source in the site repository's `CONTENT_REVIEW.md`, and
says when a result has not been shown yet.

**R-078** (changed): rule 1 is replaced by R-002. Rule 2: a card may also hold why the project exists and, folded, the
approach and the outcome. Rule 4: the pane titles may go too, and the palette is the site's own. Rule 5 is withdrawn: the
site has no shell. Rules 3 and 6 hold, rule 3 with R-077 as above.

**R-079** (changed from S-19): five CVs in each language, ten PDFs, each one A4 page.

- Addresses: those of S-17, and the same under `/sr`. PDFs: `Boris_Nikolic_CV[_<Version>][_SR].pdf`.
- Sections, in order: Summary, Experience, Projects, Skills, Education, Languages.
- Headlines: the main CV has the role line of R-002; the others are "Systems Engineer · Reliability & Infrastructure",
  "Backend Software Engineer · APIs & Integrations", "Full-Stack Software Engineer · Business Applications" and "Web
  Engineer · Portals & Dashboards".
- Every CV shows Kibnet and Fairphone as separate roles, Fairphone as a B2B contract: developing new Odoo modules,
  maintaining existing ones, code review and delivery to production. No Odoo version is named. The freelance role names
  no client. No CV names `ask-boris` or cross-shop.
- S-17's limit on Fairphone facts moves to `data/experience.ts` as of 2026-12-22. It gains the data
  volume, "roughly 12–15 million accounting, purchasing and stock records", "including 5+ million posted journal lines
  for 2025" (the owner, 2026-12-22), and loses the dashboard's load time. The owner confirmed the same day
  that the agreement with Fairphone allows publishing these figures.
- S-19's rule on projects in build holds.
- Acceptance: given each of the ten PDFs, when it is opened, then it has exactly one page; given each CV, when it is read,
  then its headline, sections and roles are those above.

### New requirements

**R-083: English and Serbian**

- Requirement: The home page, the blog and its articles, the CVs, the privacy note, the projects list and a short page
  for each project shall exist in English and in Serbian (Latin script), the Serbian ones under `/sr`. Workspace
  documents, eval pages and code stay in English, and a Serbian page that links one says so.
- Why: the owner's clients are in Serbia and abroad.
- Acceptance:
  - Given a page that exists in both languages, when its language link is followed, then the same page opens in the other.
  - Given a Serbian page fetched without running scripts, when it is read, then its language is declared as `sr-Latn`.
  - Given a page in both languages, when its head is read, then each names the other as its alternate.
- Verified by: test. Removes "Languages other than English" from "Out of scope".

**R-084: The blog**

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

**R-085: The studio's link**

- Requirement: While no address of the studio's site is set for the build, the home page shall show the studio's link as
  text marked "Coming soon" ("Uskoro"), which cannot be followed, and shall not mention the studio's assistant. When an
  address is set, it shall show the link and one sentence on the assistant, without its name.
- Acceptance: given a build of each kind, when `/` and `/sr` are read, then they show the one or the other.
- Verified by: test.

### What pull request 74 still has to change

Found by reading the branch at `0248a02` against this amendment:

1. No page a visitor starts from links to `/projects`; only keys and the "not found" page lead there. The footer has to
   link `/projects` and `/system` (R-016).
2. `/system` shows the projects list instead of the architecture, and the Serbian page still calls it the technical
   archive (R-015).
3. The Serbian pages are built with `lang="en"`; a script corrects it afterwards (R-083).
4. `ask-boris`'s page and eval results are left out of the sitemap and of `/projects` (R-018, R-070).
5. Code with no requirement stays behind: the shell, the old home sections, the status line and the "Ask" client with its
   tests.
6. The tests of the changed requirements lost their requirement's number and need it again.

### Effects outside the site

Proposed as P-024 and P-025: D-059 and D-067 no longer describe the site, C-006 loses its consumer, and `ask-boris` may
stop its service after pull request 74 is live. C-015 is unchanged: the pin file still decides which repositories show.

## S-21: the system page becomes a blog article

- Status: Approved 2026-12-22, by the owner in chat ("Odobravam, pošalji"), from OQ-069. Built in `bok1c4/prtf` pull
  request 74.
- Why: the owner, 2026-12-22: a page headed "System" does not say what the system is; it must be explained in detail
  from the first heading, or better, removed and moved to the blog, with what was designed and built also shown in
  sections across the blog.

### Changed

- **R-015** is replaced: the blog has an article, in both languages, that explains how the workspace's projects work
  together. Its first section says what they are and why they exist, before any project is named; it follows one
  example through them, says what each part is for, and says, with a date, what works, what is being built, what is
  only planned and what is retired. It links every project's page and, on GitHub, the architecture, decisions and
  contracts. `/system` and `/sr/system` lead to it.
  - Acceptance: given either old address, when it is opened, then the article opens; given the article, when it is
    read, then its first heading asks what this is, and it links all seven projects.
- **R-016**: the footer of every page links `/projects` and `/privacy`, no longer `/system`; `/projects` links the
  article.
- **R-017, R-018**: `/system` stays as an address that forwards and is not in the sitemap. `/system/docs/<name>` stays
  as it is, the architecture included (`/system/docs/architecture`), since documents link each other there.
- **R-084** adds: an article may show a project of the owner's on its topic. It then says whether the project is
  finished, being built or only an idea, and links the project's page.
- **R-070** adds: the line naming `ask-boris` as retired also links an article, in the same language, that says why it
  was retired, what its recorded runs showed and what was not measured. The article may describe the studio's
  assistant, without its name, and says while the studio's site is not public that it is not.

## S-22: the retired assistant is no longer named on the blog or in the projects list

- Status: Approved 2026-12-23, by the owner in chat ("Potvrđujem, otvori PR-ove"). Built in `bok1c4/prtf` pull request 75.
- Why: the owner, 2026-12-23: the name `ask-boris` should go, and the article about it should explain how to work with
  AI: what is free, when a subscription is needed, why an app needs an API and how it is built.

### Changed

- **R-070**: the line below the projects calls it the former portfolio assistant, without the name `ask-boris`. It
  still says that it is retired and links its page and an article in the same language. That article is a guide to free
  AI, subscriptions and APIs; one section says why the assistant was retired, what its recorded runs showed and what
  was not measured. It may describe the studio's assistant as S-21 allows.
- **R-084** adds: no article's text uses the name `ask-boris`. Addresses may contain it. The article's old address,
  `/blog/ask-boris-eksperiment`, leads to the new one in each language and is not in the sitemap.
  - Acceptance: given every article in both languages, when its text is searched, then the name is not there; given
    the old address, when it is opened, then the guide opens.

### Not changed

- The project's own page, its documents and its eval results keep their name, addresses and content.

## S-23: motion, a font for running text, system diagrams in the blog and page descriptions

- Status: Approved 2026-12-24, by the owner in chat ("Odobravam, otvori PR-ove"). Built on the branch
  `feat/motion-typography-seo` of `bok1c4/prtf`.
- Why: the owner, 2026-12-24: animations in the manner of the studio's site, better typography for the blog, a better
  look for the whole portfolio, SEO, and system diagrams in the blog's sections, such as a monolith's deployment with its
  gateway and backups, at the level of a system design.

### Changed

- **R-078**, rule 4: "the font" becomes two fonts. Headings and labels stay in the monospace font. Running text is set
  in Hanken Grotesk, kept in the site's repository with its licence, so a build still fetches no font. The printed CV
  keeps its own font.
- **R-084** adds rule 6: a section of an article may show system diagrams drawn by the site. A diagram is a made-up
  example and says so (rule 3). It is the same drawing in both languages, and every numbered box has its step as text
  under the drawing, so nothing is said by the drawing alone. On a narrow screen a diagram may scroll sideways in its
  own box (R-061 already excepts a diagram). R-078, rule 6, is not changed: it speaks of project pages.
  - Acceptance: given each article in both languages, when its sections are compared, then they show the same
    diagrams; given a diagram, when its numbered boxes are counted, then each has one step in each language.
- **R-084** also adds: an article shows its author, the day the blog's text last changed, its reading time counted from
  its own words, a list of its sections, and the previous and the next article.

### New requirements

- **R-086: A page describes itself.** Every page of the site's own shall carry its own title and description, its own
  address as the canonical one, and the share image, for a search engine and for a site that shows a link's preview.
  A page that exists in both languages names both and a default. An article says when it was written, and the site,
  the blog and each article describe themselves as structured data.
  - Acceptance: given one page of each kind in each language, when its head is read, then the title a preview shows is
    the page's own and not the site's, its address is the page's own, and the share image is named.
  - Verified by: test.
- **R-087: Motion is an extra.** The site may animate how a page and its parts arrive, mark what is under the pointer
  and show how far down a page the reader is. None of it shall carry information. For a visitor who asked for less
  motion, in print, and without scripts, nothing moves and nothing is hidden (R-019). Motion shall not lower a page's
  score (R-026) or move content after it is shown.
  - Acceptance: given an article with motion on, when it is opened, then a section below the first screen appears when
    it is scrolled to; given less motion asked for, or scripts off, then every section is shown from the start.
  - Verified by: test; R-026's measurement after release.

### Not changed

- The colours, the pane borders, the monospace font of headings and labels, the CVs' print, and R-019, R-025, R-061 and
  R-067: every page still reads without scripts, passes the accessibility check and requests nothing from another
  origin.

## S-24: a diagram in an article may draw a real system

- Status: Approved 2026-12-29, by the owner in chat ("Odobravam, otvori"), after asking for the diagram the same day
  ("dodaj dijagram beležnika u članak"); applied to SPEC.md. Built on the branch `feat/notetaker-diagram` of
  `bok1c4/prtf`.
- Why: the owner, 2026-12-29: the article on the Google Meet note-taker should show a diagram of the note-taker. S-23
  allows a diagram only as a made-up example that says so. This one draws a tool that exists, the owner's own, in a
  public repository, so "made-up example" under it would be false.

### Changed

- **R-084**, rule 6 (added by S-23): a diagram is either a made-up example that says so, or a drawing of a system of
  the owner's that the article describes. A drawing of a real system:
  - says that it is real, in the place where another diagram says that it is made up;
  - shows only what a public repository of the owner's or the site repository's `PROJECT_ARCHITECTURE.md` states, and
    has its source recorded in `CONTENT_REVIEW.md`;
  - shows no client's system, code, data or schema (rule 3 and root rule 6 are not changed).

  The rest of rule 6 holds for both kinds: the same drawing in both languages, and every numbered box with its step as
  text under the drawing.
  - Acceptance: given the article on the note-taker in each language, when its diagram is read, then it says that the
    system is real, does not say that it is a made-up example, and lists its steps; given every other diagram, then
    it says that it is a made-up example.
  - Verified by: test; the owner's review of the drawing.

### Not changed

- Rule 3 for examples and simulations: made-up data, says so, no request.
- R-019, R-025, R-061 and R-067: the diagram is drawn without scripts, passes the accessibility check, may scroll
  sideways in its own box on a narrow screen, and requests nothing.

## S-25: the knowledge notes diagram is a drawing of a real system

- Status: Approved 2026-12-29, by the owner in chat ("Odobravam, otvori"), after asking for it the same day ("dodaj
  dijagram i u članak o beleškama kao stvaran sistem"); applied to SPEC.md. Built on the branch
  `feat/knowledge-notes-real-diagram` of `bok1c4/prtf`.
- Why: the owner, 2026-12-29: the diagram in the article on the knowledge notes shows how the owner's own notes are
  arranged, so it should say that it is a real system, as the note-taker's diagram does since S-24. S-24's rule allows
  it, since the site repository's `PROJECT_ARCHITECTURE.md` describes the notes. S-24's acceptance does not: it names
  one article and says that every other diagram is a made-up example.

### Changed

- **R-084**, rule 6, the acceptance S-24 gave it: given a diagram that `CONTENT_REVIEW.md` records as a drawing of a
  real system of the owner's, when it is read in either language, then it says that the system is real, does not say
  that it is a made-up example, and lists its steps; given every other diagram, then it says that it is a made-up
  example. The diagrams recorded so are the note-taker's and the knowledge notes'.
  - Verified by: test, which names the diagrams marked as real, so that another one fails until it is recorded; the
    owner's review of the drawing.

### Not changed

- S-24's rule: what a drawing of a real system may show, where its source is recorded, and that it shows no client's
  system. The notes folder is not public, so this drawing shows only what `PROJECT_ARCHITECTURE.md` states: how the
  notes are arranged, and nothing of what they contain.
- An example beside a diagram (rule 3): made-up data, says so, no request.

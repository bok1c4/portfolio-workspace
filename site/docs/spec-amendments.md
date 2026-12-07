# Spec amendments: site

Changes to the approved SPEC.md, each written here first and applied to
SPEC.md only after the owner approves it in chat (D-008, D-019). S-1
(C-006 read at version 0.6) was applied directly on 2026-12-06 and is
recorded in SPEC.md's header.

## S-2: every project listed, each with its architecture

- Status: Draft, awaiting the owner's approval
- Asked: 2026-12-07, by the owner in the coordinating session's chat,
  relayed: "we want to improve our portfolio website instead of having the
  skills tree and how i work with ai. We want to list the projects that we
  have built also for each projects section we should be able to see the
  diagrams and the architecture and etc... How it was built just like for
  the ai projects that we have done."
- Given in the site session's chat the same day: "we can mention admin
  panel and how we have integrated and architecture behind it, the
  fairphone work should be kept private as well as rust crypto store."
- Changes: R-001, R-003, R-004, R-008, R-016, R-017, R-018, R-025. Adds
  R-070 to R-076. Design: ADR-0007 and the sections named at the end.
  Slices 2 and 3 are unchanged.

### What changes for a visitor

The home page keeps, in order: the AI portfolio block, the hero,
Experience, Home lab, About, Contact. The sections "Skills"
(`#capabilities`) and "How I work with AI" (`#ai`) are removed. The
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
  at their addresses, and the home page's sections introduction, Projects
  (`#work`), Experience, Home lab, About and Contact.
- Acceptance:
  - Given the three addresses, when each is requested, then each answers.
  - Given the home page, when it is read, then those sections are present
    and `#capabilities` and `#ai` are not.
  - Given `/resume` and the CV file, when they are compared with the
    version before S-2, then they are unchanged, the skills included
    (proposed, OQ-046).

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

- Adds: the top bar's tabs `skills` and `ai` and the keyboard chords
  `g s` and `g a` are removed; the shell's `skills` command and its file
  `ai-workflow.md` are removed (proposed, OQ-046). Every remaining
  address, tab and chord works as before.

**R-017: Addresses are fixed** (changed)

- Adds: an other project's page is `/projects/<slug>`, where the slug is
  the repository's name in lower case (`message-queue`,
  `pgpkeytypedetector`); its listed documents are
  `/projects/<slug>/docs/<path, lower case, without ".md">`; the Tokos page
  is `/projects/tokos-admin-panel`. A slug never equals a workspace
  project's name; the build fails if it would.
- The anchors `/#capabilities` and `/#ai` stop existing. `/` still
  answers.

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
  about the owner's home equipment or network beyond what the site
  showed before S-2 (OQ-048).
- Verified by: the owner's review; a test that the strings the owner
  lists in the site repository's `CONTENT_REVIEW.md` as private appear on
  no page.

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
  (OQ-045); `/resume` and the CV unchanged, the shell's `skills` and
  `ai-workflow.md` removed (OQ-046).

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
  the same data as `/projects`; `sections/Capabilities.tsx` and
  `sections/AiWorkflow.tsx` are deleted with their data, tabs, chords and
  shell entries.
- **Tests**: a second fixture of two small repositories with a pin file
  in the fixture workspace; every new requirement's test runs on it.
- **Tasks**: T-29 fetch and list the repositories; T-30 repository pages;
  T-31 Tokos page; T-32 home and navigation; T-33 accessibility and the
  privacy check. One pull request each, in that order, each with its own
  passing checks.

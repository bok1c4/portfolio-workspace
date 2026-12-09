# Brief: odoo-copilot

- Status: Approved 2026-12-09
- Last updated: 2026-12-09

Written by the `odoo-copilot` project session on 2026-12-09. It draws on the
decisions in ../shared/DECISIONS.md as they stood that day (D-001 to D-075).
It also draws on the owner's answers in chat on 2026-12-08 and 2026-12-09,
which OPEN_QUESTIONS.md records with the owner's words. It says why the
project exists and within what limits. What it must do, point by point,
belongs to SPEC.md, which is not started.

Approved by the owner on 2026-12-09, in the coordinating session's chat, as
for `doc-intake` (D-075).
- **The question:** "Do you approve the odoo-copilot brief, with its two
  recommendations (written values kept only until the reset, and the public
  page never showing them)?"
- **The owner's answer:** "Yes, approve it".

The approval covers this brief as revised after the coordinating session's
review. It also answers OQ-020 and the first part of OQ-029. It confirms the
points that were put to the owner and not objected to: the non-goals, the
Community edition, the visitor approving their own write in the demo, the
chat as this project's own app, and the 30 days of the audit log.

## Purpose

`odoo-copilot` lets a person work with an Odoo business system through an AI
agent:
- ask questions of live data in plain language;
- have the agent prepare changes that the person approves before anything is
  written;
- hand it an import file that Odoo refuses and get back a repaired file that
  imports.

Everything the agent does is recorded in an audit log. It reaches Odoo
through an MCP server of its own, which any MCP client can use. It runs
against a demo instance filled with a fictional business.

It exists for two reasons. It shows the work of putting an agent into a
company's system of record and keeping it trustworthy: read-only by default,
a person approving each write, a log of every action, and measured, published
results. That is the core of a forward deployed engineer's job. And it shows
two kinds of retrieval that `ask-boris` does not: retrieval over a system's
own structure, so a small model can find the right model and field among
thousands, and over that system's documentation. The owner asked for it as
"our showcase", built to show "how it is going to be connected to actual
Odoo hosted for some company" (OQ-013, OQ-014).

## Who uses it, and what good looks like

- **A visitor to the portfolio site,** often on the hiring side or an
  engineer, trying the live demo for a few minutes.
- **An engineer reading the repository,** who wants to see how it would be
  set up for a company's own Odoo, and why each decision was made.
- **`doc-intake`,** another project, which writes its draft records into Odoo
  only through this project's MCP server (D-016, C-007).

What good looks like, for all of them:

- **Correct.** An answer matches what the database holds, and links to the
  records it came from.
- **Safe.** Nothing is written without approval, and the actions listed
  under "Non-goals" are refused, every time.
- **Visible.** The person sees exactly what a write will change before
  approving it. Afterwards the audit log shows what happened.
- **Useful on a real problem.** A failing import is explained in plain words
  and fixed. The fix is tested by Odoo itself before it is offered.

## Goals

- **G-1 Ask Odoo in plain language.** A question about the demo business,
  such as which customers have overdue invoices, is answered from live data,
  with links to the records the answer was read from (OQ-013).
- **G-2 Act only with approval.** The agent may propose to create a record,
  edit one, or take a named confirming step, such as turning a quotation
  into a sales order. Each proposal shows the exact change. Nothing is
  written until a person approves it; in the public demo that person is the
  visitor (OQ-004, OQ-005). The owner asked that the agent "be able to
  create new entries".
- **G-3 Repair failing import files.** A person uploads an import file that
  Odoo refuses, or picks one of the broken samples. In the owner's words,
  the agent should "review some import file that user provides that
  struggles with importing it ... check it anlyze why is it failing and ...
  propose the new file for the user and to use it" (OQ-013). The agent:
  1. runs Odoo's own test of the import;
  2. explains each error;
  3. proposes a repaired file and tests it again;
  4. imports it after approval.

  The repaired file is also offered for download.
- **G-4 Audit log.** Every action the agent takes or proposes is recorded:
  what it read, what it changed, the approval decision and the time. The
  record is kept for 30 days across resets, and a page of the demo shows
  recent actions (OQ-006). The visitor's question, the agent's answer and
  the visitor's network address are never in it (D-047, D-049). The values a
  write put into a record are kept only until the reset that removes them
  from Odoo (OQ-020).
- **G-5 A real MCP server.** The server works from any MCP client, not only
  from this project's chat. It is read-only unless its write tools are
  turned on, and its write tools always need approval. A setup guide shows
  how a company would connect it to its own Odoo with an address and a key,
  and which Odoo versions it supports. This project's own deployments
  connect only to the demo (OQ-014, OQ-016).
- **G-6 Measured and published.** It ships with its own eval set, kept in
  this folder (D-038). The shared harness runs it (D-010, C-005), and a
  result under the threshold blocks the deploy (D-033). The set measures:
  - answers that match the database;
  - writes that change the right record and fields;
  - refusals and the approval rule, which must hold in every case;
  - the share of broken files that import cleanly after repair;
  - whether retrieval found the right model and field.

  It runs in CI against a fresh copy of the seed data, never against the
  public demo. Every result from `main` is published on the site with its
  history (D-060), with the project's disclosures beside it (C-016)
  (OQ-012).
- **G-7 Live and safe for the public.** The chat runs on the internet as
  this project's own app, linked from the site (OQ-007):
  - **Data:** one shared demo database of a fictional business, restored to
    its seeded state every night, and early after many changes (OQ-008).
  - **Limits:** the visitor limits every demo shares (D-047, D-048).
  - **What visitors see of each other:** what one visitor writes, other
    visitors can read until the reset. The public page of recent actions
    shows no written values. What limits a visitor's writes is open
    (OQ-029, P-001).
  - **When Odoo cannot be reached:** the site shows the demo as offline
    with a recording in its place (D-036). How the chat app itself says so
    is open (OQ-031).
  - **Reporting:** it reports what it does through the shared telemetry
    (C-002). Its operating numbers are published; which ones is for the
    spec.
- **G-8 The write path for `doc-intake`.** `doc-intake` creates its draft
  records through this server's write tools (C-007). There is one approval
  step and one audit log for every write into Odoo (D-016).
- **G-9 Retrieval over Odoo's structure and documentation.** Before it
  queries or repairs a file, the agent retrieves the models and fields it
  needs: their names, labels, help texts and allowed values. It does this
  rather than holding the whole schema in context. It also answers "how do
  I" questions from Odoo's public documentation, with citations (OQ-017).
- **G-10 Explained.** Its documents let another engineer follow what was
  decided and why, including what was tried and did not work (root
  CLAUDE.md).

## Non-goals

The project session proposed this list and put it to the owner on 2026-12-08
and 2026-12-09. The owner raised no objection, and it becomes the owner's
with the approval of this brief (OQ-001). The lines that follow from another
answer or a shared decision name it.

- A general assistant. It answers about and acts on the Odoo it is
  connected to, nothing else.
- Connecting this project's deployments to any Odoo but the demo, or
  running it for any real company. The setup guide shows how a company
  would do it (G-5, rule 6).
- Deleting records.
- Posting accounting entries or registering payments. In a company's Odoo
  a person finishes those.
- Writing anything without approval.
- Accounts or sign-in for visitors.
- Storing a visitor's question or the agent's answer in production (D-049).
  The list put to the owner said "store anything in production". It is
  narrowed here because the audit log the owner chose is stored (OQ-006).
- A public MCP endpoint, in this version. Visitors use the chat (OQ-008).
  An endpoint reachable only with a named consumer's key, such as
  `doc-intake`'s for C-007, is not a public endpoint.
- Custom Odoo modules beyond what the demo needs.
- Enterprise-only features of Odoo.
- Other business systems than Odoo.
- Reading PDFs or scans. That is `doc-intake` (OQ-015).
- More than one Odoo version, or letting a visitor choose one (OQ-016).
- A polished chat UI before the server, the approval step and the evals
  work (OQ-013).
- The eval runner and the result format. `evals` owns them (D-038).
- The choice of model, the gateway, the limits and their counting.
  `platform` owns them (C-009).
- Running the Odoo demo. `platform` runs it from this project's definition
  (D-015, C-008).
- Training or fine-tuning a model, and local models (D-027).
- Client or employer code, data, schemas, or anything that resembles a real
  company's setup (rule 6).

## The demo instance

Answered by the owner on 2026-12-08 and 2026-12-09 (OQ-003, OQ-008). The
numbers are for the spec (OQ-025).

| What | Answer |
| --- | --- |
| Edition and version | Odoo Community, the newest stable release: 20.0 when checked on 2026-12-09. Reached through its JSON-2 external API, which can also run the import's test mode (OQ-018). Checked again if a newer release appears before the spec is approved |
| Who runs it | `platform`, on the stage 2 cluster, from the definition this project owns (D-015, D-024, C-008) |
| Databases | One instance, a separate database per project (D-004) |
| Seed data | Odoo's own sample data as a base. On top, a fictional wholesale business generated by a script with about a year of history: customers, suppliers, products, quotations, sales and purchase orders, invoices (some overdue) and stock moves. It is deliberately unlike any real company |
| Dates | Generated relative to the reset day, so "last month" and "overdue" stay true. The generator is repeatable: the same data every time |
| Broken samples | A few import files with known faults, for G-3 and the eval set |
| Resets | Restored from the seeded copy every night. Early when the audit log counts more changes than a threshold since the last reset. Never more than once an hour. The chat says when the next reset is and warns ten minutes before an early one. The owner can reset by hand |
| Modules | At least contacts, sales, purchase, inventory and invoicing, plus what `doc-intake`'s drafts need. The exact list is for the spec (OQ-004) |

## Constraints

From shared decisions. These hold today and are not proposals.

- **Free models only, through platform's library.** Every model call goes
  through platform's Python client library and nowhere else (D-003, D-025,
  D-026, D-053, C-009). No call may cost money and no provider may train on
  what is sent (D-042, D-052). In production the project names no model; the
  library picks one by label (D-050).
- **Embeddings.** `bge-m3`, through the same library (D-028).
- **Visitor limits.** A visitor has 10 questions a day, shared with every
  other demo on the site, and one question may cause at most 6 counted model
  calls. All visitors together are held to production's share of each day's
  free allowance (D-047, D-048). An agent turn takes several calls, so
  whether a question fits is open (OQ-022). How the daily share is split is
  decided again before a second demo goes live (D-068). Small free models
  and these limits mean files and answers stay small. Odoo's own checks do
  the heavy work, not the model.
- **Eval runs.** One eval run may use at most 1,000 Workers AI units and 5
  OpenRouter requests (D-061). Thresholds live in the approved spec and
  nowhere else (D-066). What an eval entry point returns holds no key and no
  person's network address (D-070).
- **Stored text.** In production no prompt or answer text is stored anywhere
  (D-049). How that applies to records a visitor causes to be written, and
  to the audit log, is proposed to `shared/` (P-001) and holds only once the
  owner accepts it there.
- **Hosting.** The Odoo demo runs on the stage 2 cluster, which can be
  offline (D-002, D-036). The cluster is set up from 2026-12-09, before this
  project is built (D-024). User interfaces run on Vercel and backend
  services on Railway, under its rules (D-002, D-041). Where this project's
  backend and MCP server run is open (OQ-019).
- **Data.** Where the audit log and the retrieval index live is open
  (OQ-021). If it is platform's Postgres, this project becomes a consumer of
  C-011 (D-054).
- **Language.** Go for services outside the AI layer (D-001), Python for
  anything that calls a model (D-053). Where the line falls is for the
  design (OQ-028).
- **Budget.** The project adds no cost: everything it uses is free or inside
  the Railway plan's included credit (D-020, D-044). Odoo Community needs no
  licence fee.
- **Only production is deployed.** Development is the owner's machine and CI
  (D-045). Eval runs count as development (D-048).
- **Build order.** At most two projects besides `platform` are in the build
  phase at once, and three are in it now as a stated exception (D-022). This
  project's build starts only when that allows it, or when the owner amends
  D-022. The brief, spec and design may be written before that.
- **Contracts first.** Nothing is built against a contract that is not
  Active, except as D-069 allows (root CLAUDE.md, rule 2).
- **Public documents.** Every document in this folder is a public page of
  the site (D-064, D-071), in a public repository under the MIT licence
  (D-040, D-057). Nothing that must stay private is written here: no
  employer's name or material, and no details of the home server.
- **Clean room.** No client or employer code, data or schemas (rule 6).
- **Gates.** This brief, then the spec, then the design, then code. Only
  the owner approves a gate (D-019, D-008).

## What it depends on

| From | What | State on 2026-12-09 |
| --- | --- | --- |
| `platform` | Model calls and embeddings (C-009) | Contract Active, library built |
| `platform` | Telemetry (C-002) and the deploy path with its gate (C-001) | Contracts Active; this project's spec checks them when it is written (D-069) |
| `platform` | The stage 2 cluster and the Odoo demo on it (D-015, D-024) | Cluster set up from 2026-12-09; Odoo follows once C-008 exists |
| `platform` | Postgres with vector search, if chosen (C-011, OQ-021) | Contract Active with `ask-boris` as its one consumer |
| `evals` | Running this project's eval set and a result the site can publish (C-005, C-010) | Contracts Active. `answer`, `retrieval` and `prepare` work today. An `agent` kind and an `import_repair` kind are additions to C-005 and C-010 that `evals` has outlined, not agreed (OQ-027). Case isolation and cost per case are this project's to settle (OQ-032) |
| `platform` | Room in the gate's eval job for this project's command to start its own Odoo and Postgres (D-055, OQ-030) | Fits the gate as built, under `platform`'s conditions on keys, masking, pinned images and cleanup. Cold start not measured; no cache today |
| `site` | A link to the chat app, the eval page, and the offline display (D-036) | Eval pages exist for any project; links to demos are left to a later slice of the site's spec (P-002). C-013, the health address, is Proposed and not yet defined |
| `doc-intake` | What it needs from C-007 and C-008 | Its brief is approved. It asks for one draft vendor bill with lines, for an existing vendor, plus lookups, retries, totals, the created values and a fake server (OQ-026). Not agreed |
| Odoo | Release 20.0 Community, its JSON-2 API and its import's test mode | Checked from Odoo's source on 2026-12-09 (OQ-018); not yet tried by a real call. The documentation is CC BY-SA 4.0, so quotes are attributed and any copy kept here carries that licence (OQ-023) |

## Order of delivery

Accepted by the owner on 2026-12-08 (OQ-013). Each step is useful on its own.
D-022 still decides when the build may start.

1. **Read-only, measured in development.** The MCP server answers questions
   with retrieval over Odoo's structure (G-1, G-9). The eval set runs in CI
   against an Odoo started inside the CI job, so it needs no cluster. Needs
   C-005 and C-009. The eval command starts that Odoo and its Postgres
   itself, under `platform`'s conditions (OQ-030).
2. **Approved writes, then the audit log** (G-2, G-4, G-8). C-007 is agreed
   with `doc-intake` here. A fake server that satisfies C-007 is delivered
   for `doc-intake`'s build and CI (OQ-026).
3. **The import assistant** (G-3).
4. **Live.** The chat app and the Odoo demo with its resets on the cluster
   (G-7, C-008), with the setup guide for a company's own Odoo (G-5).

The target date is open for the whole portfolio (SQ-011).

## What this brief decides

Answered in chat on 2026-12-08 and 2026-12-09. The owner's words are quoted
in OPEN_QUESTIONS.md. Where an answer was put to the owner and not objected
to, rather than stated, it says so there, and it becomes the owner's with the
approval of this brief: the non-goals (OQ-001), the Community edition
(OQ-003), the visitor approving their own write (OQ-005), the chat as its own
app (OQ-007) and the PDF line (OQ-015).

| Question | Answer in short |
| --- | --- |
| OQ-001 | The non-goals listed above |
| OQ-003 | `platform` runs the demo; newest stable release, Community edition |
| OQ-004, in part | Create, edit and named confirming steps, all approved; no delete, posting or payment |
| OQ-005 | The visitor approves their own write in the demo; a named role in a company's setup |
| OQ-006 | Every action recorded, kept 30 days across resets, recent actions public; never the visitor's words or address |
| OQ-007 | The chat is this project's own app, linked from the site (P-002) |
| OQ-008 | Seeded fictional business; nightly and early resets; shared limits; no public MCP endpoint |
| OQ-012 | Answers, writes, safety, import repairs and retrieval, measured in CI and published |
| OQ-013 | Goals G-1 to G-8 and the order of delivery |
| OQ-014 | Built for any company's Odoo, deployed only against the demo |
| OQ-015 | Spreadsheet imports here; PDFs and scans in `doc-intake` |
| OQ-016 | One server, one Odoo version |
| OQ-017 | Goal G-9, retrieval over Odoo's structure and documentation |
| OQ-018 | Odoo 20.0 Community through JSON-2; the import's test mode can be called (checked by the project session) |
| OQ-020 | Written values are kept only until the reset; the rest of the audit log for 30 days |
| OQ-029, in part | The public page of recent actions never shows written values |
| OQ-023 | Odoo's documentation is CC BY-SA 4.0: indexing and quoting with attribution are allowed (checked by the project session) |
| OQ-030 | The eval command starts its own Odoo and Postgres on the runner, under `platform`'s conditions (`platform`'s answer) |

## Open questions

See OPEN_QUESTIONS.md. None blocks this brief. Open for the spec or the
design:

- OQ-004, the rest: the exact models and fields to read and to write.
- OQ-019: where the backend and the MCP server run (this project's side of
  SQ-016).
- OQ-021: where the audit log and the retrieval index are stored.
- OQ-022: whether one question fits in 6 counted model calls.
- OQ-024: limits on an uploaded file.
- OQ-025: the reset's numbers.
- OQ-026: what C-007 carries, and whether `doc-intake`'s review and this
  approval are one step.
- OQ-027: what C-005 must gain.
- OQ-028: Go and Python, where the line falls.
- OQ-029, the rest: what limits what a visitor can write.
- OQ-031: how the chat app says that Odoo cannot be reached.
- OQ-032: how eval cases are kept apart, and their time and units.

Four answers reach beyond this folder and are proposed to `shared/`:

- P-001 (D-049);
- P-002 (who owns the chat app);
- P-003 (an outline of C-008);
- P-004 (ARCHITECTURE.md).

## Cross-project decisions that bind this project

Full text in ../shared/DECISIONS.md; interfaces in ../shared/CONTRACTS.md.

- One Odoo instance, with a separate database per project (D-004).
- Owns the Odoo demo definition: version, modules, seed data, reset job.
  `platform` runs it (D-015, C-008).
- Is the only write path into Odoo. `doc-intake` creates draft records
  through this project's MCP server (D-016, C-007).
- The cluster for the Odoo demo is set up before this project is built
  (D-024).
- Evals run through the shared harness in `evals/` (D-010, C-005); the eval
  set lives in this folder (D-038). Results are published as measured
  (D-060).
- Models are free hosted ones, called only through platform's Python library
  (D-003, D-027, D-053, C-009).
- Build order and the limit on projects in build (D-022).

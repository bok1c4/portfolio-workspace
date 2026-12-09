# Brief: doc-intake

- Status: Approved 2026-12-08
- Last updated: 2026-12-08

> **Checkpoint, 2026-12-09.** The text below records the approved brief.
> The [draft spec](SPEC.md) and [status](STATUS.md) track the later decisions:
> one approval step, the applied stored-text proposal, and the registered
> C-007 and C-008 files.

Written by the `doc-intake` project session on 2026-12-08 from the decisions
in ../shared/DECISIONS.md as they stood that day (D-001 to D-074). It says why
the project exists and within what limits. What it must do, point by point,
belongs to SPEC.md, which is not started.

Eleven questions blocked it. The owner was asked them in chat on 2026-12-08
and answered "you can answer them for me", so each is settled here by the
session's recommendation, recorded in OPEN_QUESTIONS.md. A point that rests
on such an answer names its question, and "What this brief decides" near the
end lists them all. They became the owner's decisions with the approval of
this brief: the owner, shown all eleven answers in chat on 2026-12-08, wrote
"Approve the brief".

## Purpose

`doc-intake` reads a business document, a PDF or a scan, and turns it into
structured data. A person checks that data in a review queue, corrects what
is wrong, and accepts it. Only then does it become a draft record in a demo
Odoo instance. How often the reading is right is measured on a fixed set of
documents and published.

It exists for two reasons. It shows the most common piece of applied AI work
in a business: getting data out of paperwork and into the system of record,
with a person kept in control and the error rate stated openly. And it is a
piece of the portfolio that has to work with another one: its only way into
Odoo is `odoo-copilot`'s MCP server (D-016), so it shows two projects held
together by a contract.

## Goals

- **G-1 Documents to structured data.** A document comes in as a PDF or a
  scanned image and comes out as named fields with values, each one traceable
  to the document it came from. The first version
  reads one document type, supplier invoices, in English (OQ-003).
- **G-2 A human review queue.** Every extraction waits in a queue until a
  person has seen it next to the document, corrected any field, and accepted
  or rejected it. Nothing leaves the queue toward Odoo without that step.
  In the public demo the visitor is the reviewer, on a fixed set of synthetic
  documents (OQ-008, OQ-012).
- **G-3 Draft Odoo records.** An accepted extraction becomes a draft record
  in this project's own database of the shared Odoo demo (D-004), created
  only through `odoo-copilot`'s MCP server (D-016, C-007). The record is one
  draft vendor bill with its lines, for a vendor that already exists in the
  demo data (OQ-004).
- **G-4 Measured accuracy.** It ships with its own eval set, kept in this
  folder (D-038): documents whose correct values are known. The shared
  harness runs it (D-010, C-005), and a result under the threshold blocks the
  deploy (D-033). The documents are generated from known records, so the
  correct values exist by construction, and each field is scored by
  comparison with them, without a judge model (OQ-006, OQ-007).
- **G-5 Published as measured.** Every eval result from `main` is published
  on the site with its history, good or bad (D-060), with the project's eval
  disclosures beside it (C-016).
- **G-6 Live and observable.** It runs on the internet, reached from the
  portfolio site, within the limits every public demo shares (D-047, D-048),
  and reports what it does through the shared telemetry (C-002). It
  publishes its own operating numbers; which ones is for the spec.
- **G-7 Explained.** Its documents let another engineer follow what was
  decided and why, including what was tried and did not work.

## Non-goals

The list as a whole answers OQ-001. The lines that cite a decision held
already.

- Anything in Odoo beyond a draft. It does not confirm, post, pay or delete a
  record, and it does not change one that already exists.
- Writing to Odoo by any path other than `odoo-copilot`'s MCP server (D-016).
- Owning, configuring or resetting the Odoo demo. `odoo-copilot` owns its
  definition and `platform` runs it (D-015).
- Real documents. Every document is synthetic (root CLAUDE.md, rule 6), and
  a visitor cannot upload one (OQ-012).
- Document types other than the first, in this version; languages other than
  English; handwriting.
- Creating vendors, products or any other master data in Odoo.
- Intake channels: no mailbox, no folder watching, no scanner integration.
- A general document question-answering tool. It extracts named fields; it
  does not chat about a document.
- The eval runner and the result format. `evals` owns them (D-038).
- The choice of model, the gateway, the limits and their counting.
  `platform` owns them (C-009).
- Accounts or sign-in for visitors.
- Training or fine-tuning a model, and local models (D-027).
- Client or employer code, data, schemas or document layouts.

## Constraints

From shared decisions. These hold today and are not proposals.

- **Free models only, through platform's library.** Every model call goes
  through platform's Python client library and nowhere else (D-003, D-025,
  D-026, D-053, C-009). No call may cost money and no provider may train on
  what is sent (D-042, D-052). In production the project names no model; the
  library picks one (D-050).
- **Images.** The library takes images, not PDFs: this project turns pages
  into images before it calls a model (C-009). A request with an image is
  answered only by the one model that reads images and has no fallback: when
  that model has no allowance left or refuses, the request is refused
  (D-043, D-050, D-052). Platform has not yet confirmed that an image passes
  through the gateway (C-009, rule C009-6).
- **Visitor limits.** A visitor has 10 questions a day, shared with every
  other demo on the site, and one question may cause at most 6 counted model
  calls. All visitors together are held to production's share of each day's
  free allowance (D-047, D-048). What counts as one question here is for the
  spec (OQ-018). How the daily share is split is decided again by the owner
  before a second demo goes live (D-068).
- **Eval runs.** One eval run may use at most 1,000 Workers AI units and 5
  OpenRouter requests (D-061). Reading an image costs more than a text
  question, so this bounds the size of the eval set. Thresholds live in the
  approved spec and nowhere else (D-066).
- **Stored text.** In production no prompt or answer text is stored
  anywhere (D-049). A review queue has to hold what was extracted until a
  person has reviewed it. This brief reads D-049 as protecting what a
  visitor sends: text extracted from this project's own synthetic documents
  may be kept in the queue and in Odoo, and a visitor's corrections are kept
  only as long as the review item lives, never in logs or telemetry
  (OQ-013). That reading changes a shared decision's wording, so it is also
  proposed to `shared/` (P-001) and holds only once the owner accepts it
  there.
- **Language.** Python for the service, because it calls models and the
  model library exists only in Python (D-053). D-001 (Go) covers services
  outside the AI layer, and this project plans none.
- **Hosting.** Stage 1 hosting is Vercel for user interfaces and Railway for
  backend services; a Railway service sleeps when idle, keeps nothing
  stateful, and has a stated memory budget that is measured and published
  (D-002, D-041). The Odoo demo runs on the stage 2 cluster, which can be
  offline; a demo that depends on it then shows as offline (D-036). This
  project's backend runs on Railway, so that only the step into Odoo depends
  on the cluster (OQ-015; proposed as this project's side of SQ-016, P-002).
- **Its own pages.** The review queue's pages are this project's own app on
  Vercel; the site links to it and shows its eval page (OQ-014, P-003).
- **Data.** If it keeps data, it does so in Postgres that `platform` owns, as
  a consumer of C-011 (D-054).
- **Budget.** The project adds no cost: everything it uses is free or inside
  the Railway plan's included credit (D-020, D-044).
- **Only production is deployed.** Development is the owner's machine and CI
  (D-045). Eval runs count as development (D-048).
- **Odoo.** One shared instance, a separate database for this project
  (D-004). This project never reaches Odoo directly (D-015, D-016).
- **Public documents.** Every document in this folder is a public page of
  the site (D-064, D-071), in a public repository under the MIT licence
  (D-040, D-057). Nothing that must stay private is written here.
- **Build order.** `doc-intake` is built after `odoo-copilot`, and at most
  two projects besides `platform` are in the build phase at once (D-022).
  The brief and the spec may be written before that.
- **Contracts first.** Nothing is built against a contract that is not
  Active, except as D-069 allows (root CLAUDE.md, rule 2).
- **Evals.** The eval set and its published result are part of the project
  (root CLAUDE.md, rule 5). What an eval entry point returns holds no key and
  no person's network address (D-070).
- **Clean room.** No client or employer code, data or schemas (rule 6).
- **Gates.** This brief, then the spec, then the design, then code; only the
  owner approves a gate (D-019, D-008).

## What it depends on

| From | What | State on 2026-12-08 |
| --- | --- | --- |
| `platform` | Model calls with images (C-009) | Contract Active, library built; image input through the gateway not confirmed |
| `platform` | Telemetry (C-002) and the deploy path with its gate (C-001) | Contracts Active; this project's spec checks them when it is written (D-069) |
| `platform` | Postgres, if the review queue keeps data (C-011) | Contract Active with `ask-boris` as its one consumer; this project is not yet a consumer |
| `platform` | The Odoo demo on the stage 2 cluster, with this project's own database (D-004, D-015) | Cluster set up from 2026-12-09 (D-024); Odoo follows once C-008 exists |
| `odoo-copilot` | Draft record creation through its MCP server (C-007) | Proposed, no file; `odoo-copilot`'s brief is not approved |
| `odoo-copilot` | The demo definition, which must hold what this project's drafts need: modules and seed data (C-008) | Proposed, no file (OQ-020) |
| `evals` | Running this project's eval set and a result the site can publish (C-005, C-010) | Contracts Active; C-005 knows the output kinds `answer` and `retrieval`, so scoring extracted fields is a contract change to ask for at spec time (OQ-021) |
| `site` | A way from the site to the demo, and the eval page | Eval pages exist for any project; demos of this project are left to a later slice of the site's spec (P-003) |

## Order of delivery

Each step is useful on its own, and only the last one waits for
`odoo-copilot` (OQ-016). D-022 still decides when the build may start.

1. **Measured in development.** Documents are read into structured data and
   the eval set runs and publishes a result. Needs C-005 and C-009 only.
2. **Review queue live.** A person reviews, corrects and accepts extractions
   on the internet. Needs the deploy path and the way in from the site.
3. **Drafts in Odoo.** An accepted extraction becomes a draft record. Needs
   C-007, C-008 and the Odoo demo on the cluster.

The target date is open for the whole portfolio (SQ-011).

## What this brief decides

Settled by the session's recommendation under the owner's words "you can
answer them for me" (2026-12-08), and confirmed by the owner's approval of
the brief the same day.

| Question | Answer in short |
| --- | --- |
| OQ-001 | The non-goals listed above |
| OQ-003 | One document type first: supplier invoices, in English, as PDFs and scans |
| OQ-004 | One draft vendor bill with lines per accepted invoice; the vendor must already exist |
| OQ-006 | Documents are generated from invented records; the record is the ground truth |
| OQ-007 | Fields correct, documents fully correct, and problems correctly flagged; scored by fixed rules, published as eval results |
| OQ-008 | The visitor is the reviewer and may correct any field, accept or reject |
| OQ-012 | No uploads; a fixed synthetic set |
| OQ-013 | D-049 protects what a visitor sends; extracted synthetic text may be kept (needs P-001) |
| OQ-014 | This project owns its review pages; the site links to them (P-003) |
| OQ-015 | The backend runs on Railway (P-002) |
| OQ-016 | Three steps: measured in development, review queue live, drafts in Odoo |

## Open questions

See OPEN_QUESTIONS.md. None blocks this brief. Open for the spec or the
design:

- OQ-017: whether the reviewer's acceptance and `odoo-copilot`'s approval of
  the write are one step.
- OQ-018: what counts as one question under D-047.
- OQ-019: how a document is read (the extraction approach).
- OQ-020: what C-007 and C-008 must carry for this project.
- OQ-021: what C-005 must gain to score extracted fields.
- OQ-011: the full list of what this project needs from `platform`.

Three answers reach beyond this folder and are proposed to `shared/`: P-001
(D-049), P-002 (SQ-016) and P-003 (who owns the review pages).

## Cross-project decisions that bind this project

Full text in ../shared/DECISIONS.md; interfaces in ../shared/CONTRACTS.md.

- One Odoo instance, with a separate database per project (D-004).
- Writes to Odoo only through `odoo-copilot`'s MCP server, never directly
  (D-016, C-007).
- Does not own or configure the Odoo demo instance (D-015).
- Evals run through the shared harness in `evals/` (D-010, C-005); the eval
  set lives in this folder (D-038).
- Models are free hosted ones, called only through platform's Python library
  (D-003, D-027, D-053, C-009).

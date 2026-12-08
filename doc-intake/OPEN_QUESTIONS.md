# Open questions: doc-intake

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

A line starting "Recommendation:" is the project session's and is not a
decision. An answer is recorded in the owner's own words, in quotation marks,
with the date it was given in the `doc-intake` session's chat.

## Open

### Blocking the brief

- **OQ-001** (2026-12-03) What are the non-goals of this project? None were stated at initialization.
  Recommendation (2026-12-08): the list under "Non-goals" in BRIEF.md.
- **OQ-003** (2026-12-03) Which document types are in scope?
  Recommendation (2026-12-08): one type in the first version, supplier invoices, in English, as PDFs with a text layer and as scanned images. One type measured well says more than three measured thinly, and the eval run's limit (D-061) holds only a few dozen image readings. A second type is added later by a change to the brief.
- **OQ-004** (2026-12-03) Which Odoo records are drafted from them?
  Recommendation (2026-12-08): one draft vendor bill with its lines for each accepted invoice. The vendor must already exist in the demo data; an invoice whose vendor is not found is flagged for the reviewer and no vendor is created. Nothing is confirmed or posted.
- **OQ-006** (2026-12-03) Where do the synthetic documents come from, and how is ground truth for accuracy produced?
  Recommendation (2026-12-08): a script in this folder invents the records (made-up companies, items, amounts) and renders each one as an invoice in several layouts, with a degraded copy that looks scanned. The record a document was rendered from is its ground truth, so nobody labels by hand and no label is recorded as the owner's (D-072 does not come into play). The set is committed and fixed; a change to it is disclosed (C-016).
- **OQ-007** (2026-12-03) How are the accuracy metrics defined, and where are they published?
  Recommendation (2026-12-08): three numbers from the eval set: the share of fields read correctly, per field; the share of documents with every field correct; and the share of documents correctly flagged when something on them cannot be read or does not add up. Each field is compared with the ground truth by a fixed rule, with no judge model (D-062 does not come into play). Published as eval results on the site (D-060, C-010). What visitors correct in the live queue is not published as accuracy, because a visitor's correction is not ground truth. Thresholds are set in the spec (D-066).
- **OQ-008** (2026-12-03) Who acts as the human reviewer in a public demo, and what can a reviewer change?
  Recommendation (2026-12-08): the visitor is the reviewer. They pick a document from a fixed set, see the extraction beside the document, may correct any field, and accept or reject it. The set includes documents the pipeline reads wrongly, so the review step has something to catch.
- **OQ-012** (2026-12-08) May a visitor upload a document of their own?
  Recommendation: no, in this version. An uploaded document may be a real one with personal or business data; it would be sent to a model provider and its contents would land in the queue and in Odoo. That goes against rule 6 and D-049. The visitor picks from the fixed synthetic set.
- **OQ-013** (2026-12-08) D-049 says no prompt or answer text is stored anywhere in production. A review queue must hold what was extracted until a person has reviewed it, and an accepted extraction is stored in Odoo as a draft. How does D-049 apply here?
  Recommendation: the owner states that D-049 protects what a visitor sends, and that text extracted from this project's own synthetic documents may be kept in the queue and in Odoo. A visitor's corrections are the one piece of visitor-typed text: they are kept only as long as the review item lives, are never written to logs or telemetry, and are cleared with the Odoo demo's reset. Proposed to `shared/` as P-001 once answered.
- **OQ-014** (2026-12-08) Who owns the pages of the review queue: this project, as its own small web app that the site links to, or `site`, as pages of the site that call this project's service (the way the "Ask" page calls `ask-boris`, D-067)? `shared/ARCHITECTURE.md` says the site "links to" the review queue; the root CLAUDE.md says the site hosts each project's demo.
  Recommendation: this project owns its review queue pages as its own app on Vercel, and the site links to it and shows its eval page. The review screen (document beside fields, corrections, accept) is most of what this project demonstrates, and it would be the largest thing in the site's repository if it lived there.
- **OQ-015** (2026-12-08) Where does the backend run: on Railway, inside the memory budget of D-041, or on the stage 2 cluster, where it is offline whenever the cluster is? This is SQ-016, which also covers `odoo-copilot`.
  Recommendation: Railway. Reading and reviewing then work whenever the site is up, and only the last step, creating the draft in Odoo, depends on the cluster. When Odoo cannot be reached the demo says so (D-036) and the accepted item waits.
- **OQ-016** (2026-12-08) In what order is the project delivered, and may the steps that do not need Odoo be built before `odoo-copilot` provides C-007?
  Recommendation: the three steps under "Order of delivery" in BRIEF.md: measured in development, then the review queue live, then drafts in Odoo. D-022 still decides when the build may start at all.

### Not blocking the brief

- **OQ-011** (2026-12-03) What does this project need from platform? Each becomes an entry in ../shared/CONTRACTS.md.
  Note (2026-12-08): known so far, all existing contracts: C-001 (deploy), C-002 (telemetry), C-009 (model calls with images), and C-011 (Postgres) if the queue keeps data. Platform has not confirmed that an image passes through the gateway (C-009, rule C009-6). The full list is written with the spec.
- **OQ-017** (2026-12-08) Are the reviewer's acceptance in this project's queue and the approval `odoo-copilot` requires before a write one step or two? `shared/ARCHITECTURE.md` leaves it to the two specs.
  Recommendation: one step for the person. The reviewer's acceptance is carried through C-007 as the approval, and `odoo-copilot` records it in its audit log. Needs `odoo-copilot`'s agreement.
- **OQ-018** (2026-12-08) What counts as one question under D-047 for this project?
  Recommendation: one document read is one question, with at most 6 counted model calls. Reviewing and accepting call no model and are not counted.
- **OQ-019** (2026-12-08) How is a document read: the text layer of a PDF where one exists, an image model for every page, or both? For the design. Replaces the part of OQ-009 that no decision answers.
- **OQ-020** (2026-12-08) What must C-007 carry (the draft record's fields, the result, the approval) and what must the demo definition of C-008 hold for this project's database (the accounting module, vendors, products, taxes)? For the spec, with `odoo-copilot`.
- **OQ-021** (2026-12-08) C-005 knows two kinds of output, `answer` and `retrieval`, and its fixed checks are written for them. Scoring extracted fields against ground truth needs either a new output kind or a way to express it with the existing ones. For the spec, as a contract change to ask `evals` for (D-069).

## Resolved

- **OQ-002** (raised 2026-12-03, resolved 2026-12-03) Do doc-intake and odoo-copilot share one Odoo demo instance? Tracked as D-004 in ../shared/DECISIONS.md.
  Answer: One instance, separate database per project (D-004). Accepted by the owner.
- **OQ-005** (raised 2026-12-03, resolved 2026-12-03) How are draft records written to Odoo: directly, or through odoo-copilot's MCP server? Either way it may be an interface for ../shared/CONTRACTS.md.
  Answer: Through odoo-copilot's MCP server, never directly (D-016, C-007). Accepted by the owner.
- **OQ-009** (raised 2026-12-03, resolved 2026-12-08) Which extraction approach and model providers, and are local models used? Tracked as D-003.
  Answer: Decided by the owner in ../shared/DECISIONS.md. Only free hosted models, reached through platform's library and gateway (D-003, D-025, D-053, C-009); Cloudflare Workers AI first, OpenRouter's free models as the fallback (D-042, D-052); a request with an image goes to the one model that reads images and has no fallback (D-043, D-050, D-052); no local model (D-027). The extraction approach is not decided by any of these and continues as OQ-019.
- **OQ-010** (raised 2026-12-03, resolved 2026-12-08) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.
  Answer: Decided by the owner in ../shared/DECISIONS.md: Go for services outside the AI layer (D-001), and Python for a service that calls models, because the model library exists only in Python (D-053). This project's service calls models, so it is Python.

## Proposed changes to shared/

None yet. Add proposals here; the coordinating session applies them.

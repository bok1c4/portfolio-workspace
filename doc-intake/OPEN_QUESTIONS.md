# Open questions: doc-intake

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

A line starting "Recommendation" is the project session's and is not a
decision. An answer is recorded in the owner's own words, in quotation marks,
with the date it was given in the `doc-intake` session's chat.

On 2026-12-08 the owner, asked the questions that blocked the brief, answered
"you can answer them for me". Those questions are resolved below with the
session's recommendation as the answer. None of them is the owner's own
wording. The owner was then shown all eleven answers in chat and wrote
"Approve the brief" (2026-12-08), which confirms them. The coordinating
session applied P-001 to P-003 on the owner's "Yes, do all three" of
2026-12-08 (workspace pull request 278).

## Open

- **OQ-011** (2026-12-03) What does this project need from platform? Each becomes an entry in ../shared/CONTRACTS.md.
  Note (2026-12-09, with the draft spec): three existing contracts and nothing new: C-001 (deploy), C-002 (telemetry) and C-009 (model calls with images). C-011 (Postgres) is not needed if OQ-023 is answered as recommended. Still to settle with `platform`: (a) whether an image passes through the gateway, which C-009 marks unconfirmed (C009-6); (b) whether one project may describe two services under C-001, the review app on Vercel and the backend on Railway (SPEC.md R-070).
- **OQ-018** (2026-12-08) What counts as one question under D-047 for this project?
  Recommendation: one document read is one question, with at most 6 counted model calls. Reviewing and accepting call no model and are not counted. The draft spec is written this way (R-017, R-018) and the owner confirms or changes it with the spec.
- **OQ-019** (2026-12-08) How is a document read: the text layer of a PDF where one exists, an image model for every page, or both? For the design. Replaces the part of OQ-009 that no decision answers.
- **OQ-020** (2026-12-08) What must C-007 carry (the draft record's fields, the result, the approval) and what must the demo definition of C-008 hold for this project's database (the accounting module, vendors, products, taxes)? For the spec, with `odoo-copilot`.
  Note (2026-12-09): `odoo-copilot`'s contract files, both at version 0.3, answer the first part and the form of the second. C-007 carries what this project's two checks of 2026-12-09 asked for, and the draft spec refers to it as it stands. C-008 fixes the place and form of the seed file this project supplies (C008-9a; SPEC.md R-006). Still open, for the design: which vendors, tax rates and currencies the fixed set uses.
- **OQ-021** (2026-12-08) C-005 knows two kinds of output, `answer` and `retrieval`, and its fixed checks are written for them. Scoring extracted fields against ground truth needs either a new output kind or a way to express it with the existing ones. For the spec, as a contract change to ask `evals` for (D-069).
  Note (2026-12-09): the draft spec's eval plan needs three things, proposed as P-004: an output kind for extracted fields; a fixed check that listed fields equal the expected ones by stated comparison rules; a fixed check that a named flag is raised on a named field. R-052 also needs a figure per field in the published result (C-010), or another agreed place for it. Until these are agreed the eval set cannot run.
- **OQ-022** (2026-12-09) How many eval cases, and which thresholds gate the deploy (SPEC.md R-050, R-051)? D-066 allows thresholds only in the approved spec, and nothing can be measured before the build.
  Recommendation: a first set of 12 cases. 9 documents without a planted problem (3 PDFs with a text layer, 3 scans, 3 degraded scans), of which at least 5 must be read fully right; 3 documents with one planted flag each, of which at least 2 must be flagged. The gate is set low on purpose: it catches a reading that breaks. It is raised by a spec change the owner approves once the first runs are measured, with a line in the eval disclosures.
- **OQ-023** (2026-12-09) Where are a visitor's corrections kept, and for how long? D-049, as amended for this project, says they are kept only as long as the review item lives, never in logs or telemetry, and are cleared with the Odoo demo's reset.
  The two ways:
  1. **Nowhere on this project's servers.** The extraction and the corrections stay in the visitor's own browser until the item is accepted, rejected or expires. An acceptance carries the values to the backend, which passes them to C-007 and keeps nothing. The only stored copy of a correction is then the draft in Odoo, which the nightly reset removes. The backend needs no database, which D-041 asks of a Railway service anyway, and nothing has to be proven about deletion.
  2. **In this project's own database** (Postgres, C-011). A review item survives a closed browser and can be shown on another device. The corrections must then be deleted at every reset of the intake database, also an early one and also when the cluster cannot be reached, and that deletion must be proven before writes are switched on. It needs this project as a consumer of C-011 (P-005) and a way to learn of a reset from C-007 (P-006).
  Recommendation: the first. A visitor has no account, so nothing would bring them back to a stored item from another device, and the second way buys little for what it costs. The draft spec is written this way (R-060, R-061).
  With either way, how long a review item lives: recommendation, 24 hours from its read (R-029).
  History: the first draft of the spec (2026-12-09) put this as a question about verifying reset periods after a gap in connectivity, and proposed P-006. Under the first way that question does not arise.
- **OQ-024** (2026-12-09) What memory budget does the backend state under D-041, and how are operating numbers published on the site?
  Recommendation: 192 MB as a starting value, not measured (SPEC.md R-056). Railway's budgets together may be at most 512 MB (C-001), and 288 MB are stated today by `platform`'s and `ask-boris`'s services. Publishing the operating numbers of R-073 needs C-012, which has no file, or another way agreed with `platform` and `site`; until then they are recorded and not published (R-074).
- **OQ-025** (2026-12-09) How many Workers AI units does one read of a document cost? Nothing is measured, and C-009 has not confirmed image input. It decides how many cases fit in an eval run's 1,000 units (D-061; SPEC.md R-053) and how many reads a day production's share allows. The first eval run is the measurement; if 12 cases do not fit, the number of cases goes down, never the checks.

## Resolved

- **OQ-002** (raised 2026-12-03, resolved 2026-12-03) Do doc-intake and odoo-copilot share one Odoo demo instance? Tracked as D-004 in ../shared/DECISIONS.md.
  Answer: One instance, separate database per project (D-004). Accepted by the owner.
- **OQ-005** (raised 2026-12-03, resolved 2026-12-03) How are draft records written to Odoo: directly, or through odoo-copilot's MCP server? Either way it may be an interface for ../shared/CONTRACTS.md.
  Answer: Through odoo-copilot's MCP server, never directly (D-016, C-007). Accepted by the owner.
- **OQ-009** (raised 2026-12-03, resolved 2026-12-08) Which extraction approach and model providers, and are local models used? Tracked as D-003.
  Answer: Decided by the owner in ../shared/DECISIONS.md. Only free hosted models, reached through platform's library and gateway (D-003, D-025, D-053, C-009); Cloudflare Workers AI first, OpenRouter's free models as the fallback (D-042, D-052); a request with an image goes to the one model that reads images and has no fallback (D-043, D-050, D-052); no local model (D-027). The extraction approach is not decided by any of these and continues as OQ-019.
- **OQ-010** (raised 2026-12-03, resolved 2026-12-08) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.
  Answer: Decided by the owner in ../shared/DECISIONS.md: Go for services outside the AI layer (D-001), and Python for a service that calls models, because the model library exists only in Python (D-053). This project's service calls models, so it is Python.
- **OQ-001** (raised 2026-12-03, resolved 2026-12-08) What are the non-goals of this project? None were stated at initialization.
  Recommendation of the project session (2026-12-08): the list under "Non-goals" in BRIEF.md.
  Answer: the recommendation above stands, by the same words of the owner on 2026-12-08: "you can answer them for me". This question had been announced in chat but not yet put in full; the session read "them" as every question blocking the brief. The owner sees each of these answers listed when asked to approve the brief, and the approval is what confirms it.
- **OQ-003** (raised 2026-12-03, resolved 2026-12-08) Which document types are in scope?
  Recommendation of the project session (2026-12-08): one type in the first version, supplier invoices, in English, as PDFs with a text layer and as scanned images. One type measured well says more than three measured thinly, and the eval run's limit (D-061) holds only a few dozen image readings. A second type is added later by a change to the brief.
  Answer: the recommendation above stands. The owner was asked this question in the `doc-intake` session's chat on 2026-12-08 and answered: "you can answer them for me". The owner gave no answer of their own; the wording is the session's.
- **OQ-004** (raised 2026-12-03, resolved 2026-12-08) Which Odoo records are drafted from them?
  Recommendation of the project session (2026-12-08): one draft vendor bill with its lines for each accepted invoice. The vendor must already exist in the demo data; an invoice whose vendor is not found is flagged for the reviewer and no vendor is created. Nothing is confirmed or posted.
  Answer: the recommendation above stands. The owner was asked this question in the `doc-intake` session's chat on 2026-12-08 and answered: "you can answer them for me". The owner gave no answer of their own; the wording is the session's.
- **OQ-006** (raised 2026-12-03, resolved 2026-12-08) Where do the synthetic documents come from, and how is ground truth for accuracy produced?
  Recommendation of the project session (2026-12-08): a script in this folder invents the records (made-up companies, items, amounts) and renders each one as an invoice in several layouts, with a degraded copy that looks scanned. The record a document was rendered from is its ground truth, so nobody labels by hand and no label is recorded as the owner's (D-072 does not come into play). The set is committed and fixed; a change to it is disclosed (C-016).
  Answer: the recommendation above stands, by the same words of the owner on 2026-12-08: "you can answer them for me". This question had been announced in chat but not yet put in full; the session read "them" as every question blocking the brief. The owner sees each of these answers listed when asked to approve the brief, and the approval is what confirms it.
- **OQ-007** (raised 2026-12-03, resolved 2026-12-08) How are the accuracy metrics defined, and where are they published?
  Recommendation of the project session (2026-12-08): three numbers from the eval set: the share of fields read correctly, per field; the share of documents with every field correct; and the share of documents correctly flagged when something on them cannot be read or does not add up. Each field is compared with the ground truth by a fixed rule, with no judge model (D-062 does not come into play). Published as eval results on the site (D-060, C-010). What visitors correct in the live queue is not published as accuracy, because a visitor's correction is not ground truth. Thresholds are set in the spec (D-066).
  Answer: the recommendation above stands, by the same words of the owner on 2026-12-08: "you can answer them for me". This question had been announced in chat but not yet put in full; the session read "them" as every question blocking the brief. The owner sees each of these answers listed when asked to approve the brief, and the approval is what confirms it.
- **OQ-008** (raised 2026-12-03, resolved 2026-12-08) Who acts as the human reviewer in a public demo, and what can a reviewer change?
  Recommendation of the project session (2026-12-08): the visitor is the reviewer. They pick a document from a fixed set, see the extraction beside the document, may correct any field, and accept or reject it. The set includes documents the pipeline reads wrongly, so the review step has something to catch.
  Answer: the recommendation above stands. The owner was asked this question in the `doc-intake` session's chat on 2026-12-08 and answered: "you can answer them for me". The owner gave no answer of their own; the wording is the session's.
- **OQ-012** (raised 2026-12-08, resolved 2026-12-08) May a visitor upload a document of their own?
  Recommendation of the project session (2026-12-08): no, in this version. An uploaded document may be a real one with personal or business data; it would be sent to a model provider and its contents would land in the queue and in Odoo. That goes against rule 6 and D-049. The visitor picks from the fixed synthetic set.
  Answer: the recommendation above stands. The owner was asked this question in the `doc-intake` session's chat on 2026-12-08 and answered: "you can answer them for me". The owner gave no answer of their own; the wording is the session's.
- **OQ-013** (raised 2026-12-08, resolved 2026-12-08) D-049 says no prompt or answer text is stored anywhere in production. A review queue must hold what was extracted until a person has reviewed it, and an accepted extraction is stored in Odoo as a draft. How does D-049 apply here?
  Recommendation of the project session (2026-12-08): the owner states that D-049 protects what a visitor sends, and that text extracted from this project's own synthetic documents may be kept in the queue and in Odoo. A visitor's corrections are the one piece of visitor-typed text: they are kept only as long as the review item lives, are never written to logs or telemetry, and are cleared with the Odoo demo's reset. Proposed to `shared/` as P-001 once answered.
  Answer: the recommendation above stands, by the same words of the owner on 2026-12-08: "you can answer them for me". This question had been announced in chat but not yet put in full; the session read "them" as every question blocking the brief. The owner sees each of these answers listed when asked to approve the brief, and the approval is what confirms it.
- **OQ-014** (raised 2026-12-08, resolved 2026-12-08) Who owns the pages of the review queue: this project, as its own small web app that the site links to, or `site`, as pages of the site that call this project's service (the way the "Ask" page calls `ask-boris`, D-067)? `shared/ARCHITECTURE.md` says the site "links to" the review queue; the root CLAUDE.md says the site hosts each project's demo.
  Recommendation of the project session (2026-12-08): this project owns its review queue pages as its own app on Vercel, and the site links to it and shows its eval page. The review screen (document beside fields, corrections, accept) is most of what this project demonstrates, and it would be the largest thing in the site's repository if it lived there.
  Answer: the recommendation above stands, by the same words of the owner on 2026-12-08: "you can answer them for me". This question had been announced in chat but not yet put in full; the session read "them" as every question blocking the brief. The owner sees each of these answers listed when asked to approve the brief, and the approval is what confirms it.
- **OQ-015** (raised 2026-12-08, resolved 2026-12-08) Where does the backend run: on Railway, inside the memory budget of D-041, or on the stage 2 cluster, where it is offline whenever the cluster is? This is SQ-016, which also covers `odoo-copilot`.
  Recommendation of the project session (2026-12-08): Railway. Reading and reviewing then work whenever the site is up, and only the last step, creating the draft in Odoo, depends on the cluster. When Odoo cannot be reached the demo says so (D-036) and the accepted item waits.
  Answer: the recommendation above stands, by the same words of the owner on 2026-12-08: "you can answer them for me". This question had been announced in chat but not yet put in full; the session read "them" as every question blocking the brief. The owner sees each of these answers listed when asked to approve the brief, and the approval is what confirms it.
- **OQ-016** (raised 2026-12-08, resolved 2026-12-08) In what order is the project delivered, and may the steps that do not need Odoo be built before `odoo-copilot` provides C-007?
  Recommendation of the project session (2026-12-08): the three steps under "Order of delivery" in BRIEF.md: measured in development, then the review queue live, then drafts in Odoo. D-022 still decides when the build may start at all.
  Answer: the recommendation above stands, by the same words of the owner on 2026-12-08: "you can answer them for me". This question had been announced in chat but not yet put in full; the session read "them" as every question blocking the brief. The owner sees each of these answers listed when asked to approve the brief, and the approval is what confirms it.
- **OQ-017** (raised 2026-12-08, resolved 2026-12-09) Are the reviewer's acceptance in this project's queue and the approval `odoo-copilot` requires before a write one step or two? `shared/ARCHITECTURE.md` leaves it to the two specs.
  Recommendation of the project session (2026-12-08): one step for the person. The reviewer's acceptance is carried through C-007 as the approval, and `odoo-copilot` records it in its audit log. Needs `odoo-copilot`'s agreement.
  Answer: one step. The owner wrote "One step" in the `odoo-copilot` session's chat on 2026-12-09, answering that project's OQ-026, which is this question. The reviewer's acceptance is the approval, and no second screen is shown. This session did not see the chat: the coordinating session read the words in that session's transcript and relayed them, and `odoo-copilot/OPEN_QUESTIONS.md` records the same quote (workspace pull request 321, not merged when this was written). On `odoo-copilot`'s side, in its draft spec, a request without the acceptance is refused, this project's key reaches only its own tools and database, and the acceptance is written to the audit log as the approval. C-007 stays Proposed until this project's approved spec refers to it (D-069). Pull requests #323 and #325 recorded the decision in the project and in shared architecture.

## Proposed changes to shared/

- **P-001** (2026-12-08) File: DECISIONS.md
  Change: add to D-049 how it applies to `doc-intake`: the rule protects what a visitor sends. Text extracted from `doc-intake`'s own synthetic documents may be kept in its review queue and in its Odoo database. A visitor's corrections are kept only as long as the review item lives, are never written to logs or telemetry, and are cleared with the Odoo demo's reset. A visitor cannot upload a document.
  Reason: a review queue cannot exist without holding what was extracted, and D-049 as worded forbids storing any answer text in production (OQ-013). It changes the reading of a decision the owner made, so it needs the owner's word in the coordinating session, not only the delegation recorded under OQ-013.
  Status: Applied 2026-12-08 (D-049, workspace pull request 278)
- **P-002** (2026-12-08) File: OPEN_QUESTIONS.md (SQ-016)
  Change: record `doc-intake`'s side of SQ-016: its backend runs on Railway under D-041; only the step that creates a draft in Odoo depends on the stage 2 cluster, and the demo shows that step as offline when Odoo cannot be reached (D-036). `odoo-copilot`'s side stays open.
  Reason: OQ-015. Reading and reviewing then work whenever the site is up.
  Status: Applied 2026-12-08 (SQ-016, workspace pull request 278)
- **P-003** (2026-12-08) File: DECISIONS.md, and CONTRACTS.md when the site's later slice is specified
  Change: record that `doc-intake` owns the pages of its review queue as its own app on Vercel, and that the site links to it and shows its eval page, as ARCHITECTURE.md already draws it. What the site needs to link and to show the demo as offline becomes a contract entry when the site specifies its slice for demos.
  Reason: OQ-014. The root CLAUDE.md says the site hosts each project's demo, and ARCHITECTURE.md says it links to the review queue; one of the two should be made exact.
  Status: Applied 2026-12-08 (D-075, workspace pull request 278). The contract entry for the site's link follows with the site's slice for demos.
- **P-004** (2026-12-09) File: CONTRACTS.md (C-005 and C-010, which `evals` provides)
  Change: ask `evals` to add to C-005 an output kind for extracted fields (the named header fields, the lines, the flags, and `calls`), a fixed check that passes when listed fields equal the expected ones by comparison rules the contract states, and a fixed check that passes when a named flag is raised on a named field; and to say how C-010 can carry, for a run, a figure per field. The exact shape is `evals`' to draft.
  Reason: OQ-021. C-005's two kinds and its checks cannot score an extraction, and a project cannot supply a check of its own (C005-7). SPEC.md R-050 to R-052 wait for it.
  Status: Proposed
- **P-005** (2026-12-09) File: CONTRACTS.md (C-011)
  Change: add `doc-intake` as a consumer of C-011.
  Reason: only if the owner chooses the second way of OQ-023. Under the recommended first way this project keeps no data and the proposal is withdrawn.
  Status: Proposed
- **P-006** (2026-12-09) File: CONTRACTS.md (C-007, which `odoo-copilot` provides)
  Change: an identifier of the reset period on C-007's status and create tools, so that a consumer can tell after a gap whether a reset has taken place. Written with the first draft of the spec.
  Reason: only if the owner chooses the second way of OQ-023. Under the recommended first way the draft spec asks no change of C-007 version 0.3, and the proposal is withdrawn. Nothing is registered until `odoo-copilot` drafts it and the owner approves.
  Status: Proposed

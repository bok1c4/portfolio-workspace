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
"Approve the brief" (2026-12-08), which confirms them. The coordinating session applied P-001 to P-003 in pull request #278.

## Open

- **OQ-011** (2026-12-03) What does this project need from platform? Each becomes an entry in ../shared/CONTRACTS.md.
  Note (2026-12-08): known so far, all existing contracts: C-001 (deploy), C-002 (telemetry), C-009 (model calls with images), and C-011 (Postgres) if the queue keeps data. Platform has not confirmed that an image passes through the gateway (C-009, rule C009-6). The full list is written with the spec.
- **OQ-018** (2026-12-08) What counts as one question under D-047 for this project?
  Recommendation: one document read is one question, with at most 6 counted model calls. Reviewing and accepting call no model and are not counted.
- **OQ-019** (2026-12-08) How is a document read: the text layer of a PDF where one exists, an image model for every page, or both? For the design. Replaces the part of OQ-009 that no decision answers.
- **OQ-020** (2026-12-08) What must C-007 carry (the draft record's fields, the result, the approval) and what must the demo definition of C-008 hold for this project's database (the accounting module, vendors, products, taxes)? For the spec, with `odoo-copilot`.
- **OQ-021** (2026-12-08) C-005 knows two kinds of output, `answer` and `retrieval`, and its fixed checks are written for them. Scoring extracted fields against ground truth needs either a new output kind or a way to express it with the existing ones. For the spec, as a contract change to ask `evals` for (D-069).

- **OQ-022** (2026-12-09) What case count and numeric cutoffs gate R-010?
  Size the corpus after measuring representative image usage under D-061.
  Agree cutoffs for field accuracy, full-invoice accuracy and flag accuracy
  with the owner, including how false positives affect the gate.
- **OQ-023** (2026-12-09) How will the queue verify reset boundaries after a
  gap in connectivity, clear corrections at reset, and expire corrections
  that were submitted in a draft if the review item ends before reset?
  C-007 reports the next reset and has no delete or reset-notification tool.
  Agree the review-item lifecycle and any needed contract change before
  enabling writes. R-007 and R-012 depend on this.
  **Proposed answer for Boris.** Unsubmitted items expire under the
  queue's ordinary retention rule. Once a write may have reached Odoo,
  keep the review item logically alive until the provider confirms the
  reset that removed or would have removed its draft. The queue may drop
  its own copy of corrections sooner. Hiding an item does not end its
  retention lifetime while its corrections may still exist in Odoo.
  A definite refusal that proves no write occurred permits ordinary
  expiry when there is no earlier unknown attempt. The exact ordinary
  expiry duration needs owner approval.

  A verified change of period after reconnect can trigger queue cleanup
  and prove the old Odoo drafts were cleared. During a partition, hiding
  corrections and blocking writes or replay protects access. It cannot
  prove physical deletion of queue copies at the reset.

  **Retention choice for Boris under D-049.** Recommended: keep visitor
  corrections out of durable queue storage before enabling Odoo writes.
  Any transient correction state must also be cleared by reset or become
  unrecoverable independently of reconnect. Alternatively, allow durable
  queue storage only after a mechanism is proven to clear it by every
  actual reset, including early resets during a partition. Deletion on
  reconnect alone leaves a retention gap and would require a separate
  owner amendment to D-049. Keep writes disabled until the chosen rule
  passes the reset and outage checks.

- **OQ-024** (2026-12-09) What Railway memory budget is allocated to the
  backend, and how are operating numbers published on the site? Confirm
  with Platform and Site before the live queue (R-011, C-012).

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
  Status: Applied in #278. D-049 contains the Doc Intake retention clause.
- **P-002** (2026-12-08) File: OPEN_QUESTIONS.md (SQ-016)
  Change: record `doc-intake`'s side of SQ-016: its backend runs on Railway under D-041; only the step that creates a draft in Odoo depends on the stage 2 cluster, and the demo shows that step as offline when Odoo cannot be reached (D-036). `odoo-copilot`'s side stays open.
  Reason: OQ-015. Reading and reviewing then work whenever the site is up.
  Status: Applied in #278. SQ-016 now records the Railway backend and the separate Odoo dependency.
- **P-003** (2026-12-08) File: DECISIONS.md, and CONTRACTS.md when the site's later slice is specified
  Change: record that `doc-intake` owns the pages of its review queue as its own app on Vercel, and that the site links to it and shows its eval page, as ARCHITECTURE.md already draws it. What the site needs to link and to show the demo as offline becomes a contract entry when the site specifies its slice for demos.
  Reason: OQ-014. The root CLAUDE.md says the site hosts each project's demo, and ARCHITECTURE.md says it links to the review queue; one of the two should be made exact.
  Status: Applied in #278 for ownership (D-064). The later Site demo contract remains open.

- **P-004** (2026-12-09) For Evals and the coordinating session.
  Agree how C-005 carries deterministic structured extraction checks for
  R-010 and verify that C-010 can publish the derived measurements. The
  existing answer and retrieval checks do not define those comparisons.
  Status: Proposed. OQ-021 remains open.

- **P-005** (2026-12-09) For Platform and the coordinating session.
  Agree Doc Intake consumption of C-011 for the persistent review queue and
  its retention needs under D-049 (R-012). The current registered consumer
  is Ask Boris.
  Status: Proposed. OQ-011 remains open.

- **P-006** (2026-12-09) For Odoo Copilot and the coordinating session.
  Use the existing reset marker as the basis for a durable period
  identifier. Propose an atomic expected-period check on both writes
  and replays, identification of the actual accepted period in the
  result, and durable completion evidence issued only after reseeding.
  On reconnect the consumer needs to verify whether the attempted
  period ended and the old drafts were cleared, including after early
  or missed resets. This evidence concerns Odoo's data. Queue deletion
  during a partition needs its own proof under OQ-023. C-007 v0.3
  supplies a next-reset forecast.
  Status: Proposed. OQ-023 remains open.

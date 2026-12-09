# Spec: doc-intake

- Status: Draft for owner review
- Brief: Approved 2026-12-08
- Last updated: 2026-12-09

## Scope and actors

A public visitor selects and reviews a synthetic English supplier invoice.
The Doc Intake service extracts its fields and, at the final delivery step,
asks Odoo Copilot to create a draft vendor bill from the accepted revision.
Platform supplies model access, hosting and telemetry. Evals runs the
project's fixed cases, and the portfolio site publishes the results.
Delivery proceeds through measured extraction, a live review queue, and
draft creation in Odoo (G-1 to G-7, OQ-016). D-022 controls entry to build.

A **review item** is one extraction and its review state. An **accepted
revision** is the exact set of reviewed values authorized by the visitor.
A **reset period** ends when the intake Odoo database is reset.

## Functional requirements

### R-001 Synthetic invoice intake

- Requirement: Offer a fixed set of synthetic English supplier invoices in
  PDFs with text layers and scans. Generate fixtures from invented records
  across multiple layouts, including degraded scans and cases with
  extraction errors worth reviewing (G-1, G-2, OQ-003, OQ-006, OQ-012).
- Acceptance: Both formats can be selected. An arbitrary upload or unknown
  fixture ID is rejected before any model request. Each eval fixture can be
  traced to the record used to render it.
- Verified by: test.

### R-002 Structured extraction and evidence

- Requirement: Extract vendor identity, bill reference, invoice date, due
  date when stated, currency, line descriptions, quantities, pretax unit
  prices, purchase taxes and stated totals. Associate extracted values with
  source evidence visible in the review screen. Surface missing, unreadable
  and inconsistent values for review (G-1, G-2, OQ-019, OQ-020).
- Acceptance: A reviewer can locate the evidence for a returned value and
  distinguish an absent due date from an unreadable required field. A
  malformed model result cannot produce a ready-to-write draft. An invoice
  with an unreconciled total is flagged.
- Verified by: test and eval.

### R-003 Model access and accounting

- Requirement: Route model calls through C-009. Count one requested
  document read as one visitor question, within the shared ten per day and
  six counted calls per question. Review, correction, acceptance, lookup and
  draft creation make zero model calls (D-047, D-048, OQ-018).
- Acceptance: The seventh counted call is prevented. An image request sends
  page images, has no fallback, and reports when model capacity is
  unavailable. Production supplies no model name. A failed read does not
  offer a draft for approval.
- Verified by: test.

### R-004 Review and single approval

- Requirement: Show the source alongside its fields. Allow the visitor to
  correct any field and accept or reject the current revision. Acceptance
  is the sole approval for a write (G-2, OQ-008, OQ-017).
- Acceptance: Pending and rejected items cause zero writes. Accepting a
  valid revision authorizes only that revision. Changed values require
  acceptance of the changed revision before submission. The Odoo request
  carries the item ID, acceptance time and demo visitor role for audit.
  There is one approval control in the review flow.
- Verified by: test.

### R-005 Reference checks and totals

- Requirement: Resolve vendor, tax and currency against the intake
  database via the C-007 lookups. Use decimal values and C-008 per-line tax
  rounding, with at most two decimal places for quantity and unit price and
  currency precision for amounts. Carry only taxes excluded from unit
  price (G-3, OQ-004, OQ-020).
- Acceptance: An unresolved or ambiguous vendor is flagged and cannot be
  submitted until resolved. Unknown taxes and inactive currencies block
  submission. A fixture where rounding per line changes the sum compared
  with rounding once at invoice level matches the former. Distinguish
  missing stated totals from a mismatch. Show a mismatch for review and
  preserve the server-reported computed totals and match status on success.
  A mismatch alone does not constitute a provider refusal.
- Verified by: test and eval.

### R-006 Draft creation

- Requirement: In the final delivery step, submit one draft vendor bill with
  its lines through C-007 v0.3 to the intake database, using the accepted
  review item ID as its idempotency key (G-3, D-004, D-016, OQ-017).
- Acceptance: Only a successful result confirms the bill ID and draft state.
  Repeated submission of the same item and content in one reset period
  yields the same bill. A separate review of the same invoice can create
  another draft. The service can neither change existing records nor write
  master data, post bills or reach Odoo directly.
- Verified by: test against the C-007 fake and, for the final step, the demo.

### R-007 Refusals, failures and retry

- Requirement: Distinguish tool refusals, MCP protocol errors and loss of
  the response. Retain the accepted revision and key for safe retry within
  the same reset period (C007-14 to C007-17, C007-21, C007-22).
- Acceptance:
  - Vendor, tax and currency refusals surface the field problem.
    `invalid_request` and `validation_error` show a safe error.
    `not_approved` cannot advance the item, `duplicate_key` stops replay
    with changed content, and `period_limit` reports the 300-bill limit
    until reset. No refusal confirms a bill.
  - A protocol error means the call did not reach the tool. A lost
    response leaves the outcome unknown. For a timeout or lost response,
    retry the same payload and key within that reset period, including when
    the first attempt committed but its response was lost. During a reset
    or `odoo_unreachable`, keep the write unavailable.
  - When the original reset period has ended or cannot be verified, both
    automatic and reviewer-initiated retries are blocked. The item shows
    that its earlier write could not be confirmed. A reviewer can start a
    fresh review from the synthetic source with a new item ID and no
    carried-over corrections.
- Verified by: test.

### R-008 Readiness and separation of stages

- Requirement: Keep extraction and review usable independently of Odoo.
  Use C-007's intake status for draft availability, distinguishing
  intake-database readiness from Odoo process health under C-008
  (G-6, D-036, OQ-015).
- Acceptance: With the cluster or tunnel down, or the intake database
  resetting while the Odoo process is healthy, the review queue remains
  usable and the draft step shows unavailable. In the review-only release,
  accepting an item does not claim a bill exists. When available, the
  draft step uses the intake status and next reset information, including
  an earlier scheduled reset. Readiness checks call no model.
- Verified by: test.

### R-009 Demo seed data

- Requirement: Provide the synthetic fixture data at
  `doc-intake/data/odoo-seed.yaml` in the proposed C008-9a format, with
  stable keys for vendors and purchase taxes, and the active currencies
  required by the invoice set (G-3, OQ-020).
- Acceptance: Supported fixtures refer to seeded vendors, pretax purchase
  taxes and active currencies, and intentional negative cases are marked
  as such. An unchanged key resolves to the same ID across resets. The
  exact currencies, tax rates, vendors and fixture set remain OQ-020.
- Verified by: test.

## Quality requirements

### R-010 Deterministic extraction evals and deploy gate

- Requirement: Score extraction and flags against the synthetic ground truth
  with fixed comparisons and no judge model. Publish per-field accuracy,
  all-fields-correct invoice accuracy and the share of invoices correctly
  flagged for unreadable or inconsistent content (G-4, G-5, OQ-006, OQ-007).
- Acceptance: A fixed corpus covers digital PDFs, scans and degraded scans,
  readable invoices, and deliberate missing, unreadable and inconsistent
  cases. Its manifest identifies each case's expected fields and flags.
  Missing expected values and incorrect extra values count as errors.
  Whole-invoice accuracy requires all scored fields to match. Flag scoring
  includes clean cases where a flag would be a false positive. Results
  disclose case counts and comparison rules. A run stays within 1,000
  Workers AI units and five OpenRouter requests. The case count and numeric
  cutoffs require owner approval before the eval gate can be used (OQ-022).
- Verified by: eval.

### R-011 Publication and operation

- Requirement: Run and gate releases through C-001 and C-005. Publish eval
  history from main through C-010 with C-016 disclosures, including failed
  results. Deploy the review app on Vercel and the backend on Railway.
  Report operating numbers through C-002 for extraction time, outcomes,
  model usage and backend memory (G-4 to G-7, D-041, D-060, SQ-016).
- Acceptance: A result below the approved threshold blocks deployment.
  Main-run history shows passed, failed and unfinished attempts. The
  portfolio links to the demo and the eval history once the site agrees
  the linking interface. A release publishes measured memory against its
  approved budget and identifies the operating metrics and their reporting
  period. Observability uses aggregate measurements and bounded outcomes.
- Verified by: CI, monitoring and published results.

## Safety and data requirements

### R-012 Stored text and reset

- Requirement: Apply the Doc Intake clause of D-049 (P-001). Keep extracted
  text from project-owned synthetic fixtures in the review queue and Odoo
  only as allowed there. Keep visitor corrections only for the review
  item's life, never in logs or telemetry, and clear them at the Odoo demo
  reset. Accept no visitor documents.
- Acceptance: Deleting or expiring a review item ends retention of its
  corrections. Under the proposed OQ-023 rule, ordinary expiry applies to
  unsubmitted items. A submitted item, including one with an unknown
  write outcome, stays logically alive until verified reset completion.
  On loss of reset visibility, existing corrections are unavailable for
  display or replay. Before enabling writes, integration checks must
  verify that scheduled and early resets clear submitted drafts and queue
  corrections even when Doc Intake cannot reach Odoo. After
  recovery, a stale item cannot reveal or resend those corrections.
  Check provider completion after reseeding and verify queue retention
  independently during the partition. Cleanup observed only after
  reconnect is insufficient evidence of queue deletion by reset. A future
  reset timestamp or a healthy Odoo process does not prove completion
  (OQ-023, P-006).
  Inspect logs, traces and published eval output after a corrected write
  and a refusal. Neither exposes corrections, credentials or visitor
  network addresses. Eval fixtures and measurements contain synthetic
  material only.
- Verified by: test.

## Interfaces and delivery dependencies

| Contract | Doc Intake use and status |
| --- | --- |
| C-001, C-002, C-009 | Active. Deployment, telemetry and image-capable model access. Gateway image verification is tracked under OQ-011. |
| C-005, C-010, C-016 | Active. Structured extraction scoring and publication need agreement with Evals (OQ-021, P-004). |
| [C-007 v0.3](../odoo-copilot/contracts/c-007-draft-record-creation.md) | Proposed. This draft references it as the consumer. Activation requires the approved consumer spec under D-069. Build against the interface after activation. |
| [C-008 v0.3](../odoo-copilot/contracts/c-008-odoo-demo-definition.md) | Proposed. Platform is the consumer. Doc Intake supplies seed inputs and uses Odoo Copilot's C-007 status. Final delivery depends on activation and the demo deployment. |
| C-011 | Active for Ask Boris. Agree Doc Intake consumption with Platform before persistent queue work (OQ-011, P-005). |
| C-013 | Proposed between Platform and Site. Intake readiness uses C-007. The public link and its offline presentation need agreement in the site's later demo slice (P-003). |

## Traceability

| Requirement | Planned verification | Status |
| --- | --- | --- |
| R-001, R-002 | Fixture provenance, input restriction, extraction and evidence cases | Pending |
| R-003, R-004 | Model limits and accepted-revision tests | Pending |
| R-005 | Lookup and per-line rounding tests, inconsistency evals | Pending |
| R-006, R-007 | Draft-only isolation, refusal, replay and reset tests | Pending C-007 activation |
| R-008, R-009 | Stage readiness and seed stability tests | Pending for Odoo integration |
| R-010, R-011 | Eval report, gate and operating measurements | Pending OQ-021 and OQ-022 |
| R-012 | Item expiry, reset and data leakage tests | Pending |

The extraction method, exact seed contents, eval gate values and tier
budgets are tracked in [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md). Before
design begins, the owner reviews this draft and resolves the remaining
spec-level choices.

## Decisions for the spec gate

- OQ-022: approve the fixed corpus case count and numeric cutoffs for
  field accuracy, full-invoice accuracy and flag accuracy.
- OQ-023: approve the proposed expiry split and ordinary expiry duration,
  the behavior during an outage and the required reset evidence.
  P-006 remains Proposed and needs provider agreement before writes.

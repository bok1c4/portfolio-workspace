# Spec: doc-intake

- Status: Approved 2026-12-09
- Brief: approved 2026-12-08
- Last updated: 2026-12-09

Written from the approved BRIEF.md, the answers in OPEN_QUESTIONS.md, and
`odoo-copilot`'s contract files for C-007 and C-008, both at version 0.3. It
says what the system must do, never how.

A first draft of this spec, twelve requirements numbered R-001 to R-012, was
written on 2026-12-09 and never approved. This text replaces it in the form
of ../shared/CONVENTIONS.md and renumbers the requirements. CHANGELOG.md
maps the old numbers to the new ones.

Points marked **Confirmed by the owner** were choices this draft made
that no decision settled. They were put to the owner in the `doc-intake`
session's chat on 2026-12-09, listed one by one, and the owner answered
"Yes, all five". That is not the approval of this spec. "Choices the owner
confirmed" at the end lists them. A requirement that waits for another
project says so in a "Needs" line.

Approved by the owner on 2026-12-09, in the `doc-intake` session's chat:
"Approve the spec". The question put was whether the owner approves the
`doc-intake` spec at head `d6e9fd2` of workspace pull request 347, with
the point under "What this spec rests on" stated: image input for a full
page is unconfirmed, and nothing is built on it before it is. The approval
covers the whole spec, as revised after the coordinating session's review,
including the five confirmed choices, the interfaces and the eval plan
with its thresholds. Other projects' agreements named in "Needs" lines
are still to come; this approval does not give them.

One point under every read is not fully confirmed: that a page of an
invoice, as an image, passes through `platform`'s library and is read.
"What this spec rests on", under "Open questions", says what was seen, what
was not, and what follows if the answer is no.

## Scope

This spec covers:

- the fixed set of synthetic supplier invoices and the records they are made
  from;
- reading a document into named fields;
- the review queue, in which the visitor corrects, accepts or rejects;
- creating one draft vendor bill in Odoo from an accepted review, through
  `odoo-copilot`'s MCP server (C-007);
- the eval set and what is published;
- what the project runs and reports in production.

It covers the brief's goals G-1 to G-7.

It leaves out the eval harness and the result format (`evals`), the model
library, the gateway and the limits (`platform`), the Odoo demo, its seed
job and its reset (`odoo-copilot`, `platform`), and the site's pages
(`site`).

### Delivery steps

The brief orders delivery in three steps (OQ-016). Each requirement belongs
to the first step that needs it.

| Step | What is delivered | Requirements |
| --- | --- | --- |
| 1 Measured in development | Documents, reading, the eval set and its result | R-001 to R-005, R-010 to R-018, R-050 to R-054, R-062 to R-066, R-071, R-075, R-077 |
| 2 Review queue live | The review queue on the internet | R-020 to R-029, R-055 to R-057, R-060, R-061, R-067, R-070, R-072 to R-074, R-076 |
| 3 Drafts in Odoo | The draft vendor bill | R-006, R-030 to R-043 |

## Actors

- **Visitor:** an anonymous person using the review queue, held to the
  shared visitor limits (D-047). The visitor is the reviewer (OQ-008).
- **`odoo-copilot`'s MCP server:** creates the draft bill and answers the
  lookups and the status call (C-007).
- **Eval harness:** runs the eval set in CI (C-005).
- **Owner:** holds the keys and approves this spec and its thresholds.

## Glossary

- **Record:** the invented data of one supplier invoice, kept in this
  folder. It is the ground truth for its document (OQ-006).
- **Document:** one supplier invoice rendered from a record, as a PDF with
  a text layer or as a scan.
- **Scan:** a document that exists only as page images. A **degraded scan**
  is one rendered with skew, noise or low contrast.
- **Fixed set:** all documents of this project. Nothing else is ever read
  (OQ-012).
- **Read:** one run of the extraction on one document, asked for by a
  visitor or by an eval case.
- **Header fields:** `vendor_name`, `vendor_vat`, `bill_reference`,
  `bill_date`, `due_date`, `currency`, `untaxed`, `tax`, `total`.
- **Line fields:** for each invoice line, `description`, `quantity`,
  `unit_price` (before tax) and `tax_rate`.
- **Required field:** every header field but `vendor_vat` and `due_date`,
  and at least one line with all its line fields.
- **Extraction:** the header fields and lines a read returned, with its
  flags.
- **Flag:** a statement about an extraction, from this closed set:
  - `unreadable`, on one field: the document shows it, and it could not be
    read;
  - `missing`, on one required field: the document does not state it;
  - `totals_inconsistent`, on the extraction: the lines do not add up to
    the stated totals.
- **Reference problem:** a statement that a value has no counterpart in the
  intake database, from this closed set: `vendor_not_found`,
  `vendor_ambiguous`, `tax_not_found`, `currency_not_active`.
- **Planted problem:** a fault put into a document on purpose and marked in
  its record, so that the right flag or reference problem is known.
- **Equal:** how a value is compared with the record's:
  - dates as calendar days;
  - `quantity`, `unit_price`, `tax_rate` and the three totals as decimal
    numbers;
  - `currency` as an ISO 4217 code;
  - `vendor_vat` ignoring spaces and letter case;
  - `bill_reference` exactly, after trimming spaces at both ends;
  - `vendor_name` and `description` ignoring letter case and runs of
    spaces;
  - an absent `due_date` equals an absent one;
  - lines in the document's order, and the number of lines must be the
    same.
- **Computed totals:** the untaxed amount, tax and total worked out from the
  lines, with tax rounded per line, as the intake database does (C-008,
  C008-9).
- **Review item:** one extraction under review by the visitor who asked for
  the read, with an id the system issued.
- **Correction:** a value the visitor typed in place of an extracted one.
- **Acceptance:** the visitor's decision that the values shown, corrections
  included, are right. It is the one approval of the write (OQ-017).
- **Draft:** a vendor bill in state draft in the intake database.
- **Intake database:** this project's database of the shared Odoo demo
  (D-004).
- **Reset period:** the time between two resets of the intake database.
- **Seed file:** `doc-intake/data/odoo-seed.yaml`, from which the intake
  database's vendors, taxes and currencies are made (C-008, C008-9a).
- **Counted call:** a model call that counts against a visitor's question
  (C-009).

## Functional requirements

### Documents

#### R-001: Only the fixed set is read

- Requirement: The system shall read only documents of the fixed set.
- Why: non-goal "real documents"; OQ-012.
- Acceptance:
  - Given a request that names a document id outside the fixed set, when it
    arrives, then it is refused and no model is called.
  - Given the review queue, when a visitor looks for a way to submit a
    file, then there is none, and no address of the service accepts one.
- Verified by: test

#### R-002: Every document comes from a record

- Requirement: The system shall render every document of the fixed set from
  a record kept in this folder.
- Why: G-4; OQ-006. The correct values exist by construction.
- Acceptance:
  - Given the fixed set, when it is listed, then every document names
    exactly one record, and every record's values appear on its document.
  - Given a record, when its document is rendered twice, then both
    renderings state the same values.
- Verified by: test

#### R-003: PDFs and scans, in several layouts

- Requirement: The fixed set shall hold PDFs with a text layer, scans and
  degraded scans, in at least three layouts, all in English.
- Why: G-1; OQ-003.
- Acceptance:
  - Given the fixed set, when it is counted, then each of the three forms
    appears, and at least three layouts appear in each form.
- Verified by: test

#### R-004: Planted problems

- Requirement: The fixed set shall hold at least one document for each
  flag and each reference problem, with the problem marked in its record.
- Why: G-2, G-4. A review queue is only worth showing if something in it
  needs review, and a flag can only be scored if the right flag is known.
- Acceptance:
  - Given the records, when they are listed, then each of `unreadable`,
    `missing`, `totals_inconsistent`, `vendor_not_found`,
    `vendor_ambiguous`, `tax_not_found` and `currency_not_active` is marked
    on at least one.
  - Given a record without a mark, when its document is rendered, then its
    lines add up to its stated totals by the rule of computed totals.
- Verified by: test

#### R-005: Everything in a document is invented

- Requirement: Every name, address, VAT number, invoice number, product and
  amount in a record shall be invented, and every layout shall be this
  project's own.
- Why: root rule 6; non-goal "client or employer code, data, schemas or
  document layouts".
- Acceptance:
  - Given the records, when they are checked, then every vendor name comes
    from the list of invented names in this folder, and every VAT number is
    made by this project's generator, none copied from anywhere.
- Verified by: test
- Needs: the form of an invented VAT number, to settle with `odoo-copilot`
  (OQ-026). This draft would give each a country prefix that no country
  uses, so that it cannot be a real company's. The seed file names a real
  two-letter country beside it (C008-9a), and whether Odoo 20.0 with the
  demo's modules stores such a number unchanged and finds the vendor by it
  (R-030) is not checked.

#### R-006: The seed file

- Requirement: The system shall provide the seed file, listing every
  vendor, tax rate and currency its documents use, except those a planted
  reference problem leaves out on purpose.
- Why: G-3; OQ-020. A draft can only be made for a vendor that exists
  (OQ-004).
- Acceptance:
  - Given the seed file, when it is checked, then it has the form C008-9a
    gives.
  - Given a record without a planted reference problem, when it is checked
    against the seed file, then its vendor, its tax rates and its currency
    are listed there.
  - Given a changed seed file, when it is compared with the one before,
    then no entry's `key` names a different vendor or tax than it did.
- Verified by: test

### Reading

#### R-010: A read returns the named fields

- Requirement: The system shall return, for a read that succeeds, an
  extraction holding the header fields and the lines of the document.
- Why: G-1.
- Acceptance:
  - Given a document, when it is read, then the extraction holds each
    header field and each line with its line fields, in the document's
    order.
- Verified by: both

#### R-011: An extraction names its document

- Requirement: The system shall name, in every extraction, the document it
  was read from.
- Why: G-1, "traceable to the document it came from". Where on the page a
  value was read is left out (see "Out of scope").
- Acceptance:
  - Given an extraction, when it is shown or passed on, then it carries its
    document's id.
- Verified by: test

#### R-012: An unreadable value is flagged, not guessed

- Requirement: The system shall return no value for a field it could not
  read, and flag the field `unreadable`.
- Why: G-2, G-4; OQ-007.
- Acceptance:
  - Given a document whose record marks a field as planted unreadable, when
    it is read, then that field has no value and carries `unreadable`.
- Verified by: eval

#### R-013: A missing required field is flagged

- Requirement: The system shall flag a required field `missing` when the
  document does not state it.
- Why: G-2, G-4.
- Acceptance:
  - Given a document whose record marks a required field as planted
    missing, when it is read, then that field has no value and carries
    `missing`.
  - Given a document that states no due date or no VAT number, when it is
    read, then that field has no value and no flag.
- Verified by: eval

#### R-014: Totals that do not add up are flagged

- Requirement: The system shall flag an extraction `totals_inconsistent`
  when its computed totals are not equal to its stated totals.
- Why: G-2. It is the most useful thing a reviewer can be shown.
- Acceptance:
  - Given an extraction whose lines add up to its stated totals, when it is
    checked, then it is not flagged.
  - Given a document whose record marks its totals as planted inconsistent,
    when it is read, then the extraction carries `totals_inconsistent`.
  - Given lines for which rounding tax once on the whole bill gives another
    total than rounding it per line, when the totals are computed, then the
    per-line result is used.
- Verified by: both

#### R-015: A read that fails returns no extraction

- Requirement: The system shall return no extraction when the model's
  output cannot be turned into the named fields.
- Why: G-2. A partial result shown as complete would mislead the reviewer.
- Acceptance:
  - Given a model output that is not in the expected form, when the read
    ends, then its outcome is `read_failed` and nothing is offered for
    review.
- Verified by: test, with a scripted model

#### R-016: Every read ends in one stated outcome

- Requirement: The system shall end every read in exactly one of `read`,
  `limit_reached`, `no_capacity` and `read_failed`, and tell the visitor
  which.
- Why: G-6; the brief's constraint "Images": a request with an image has no
  fallback model.
- Acceptance:
  - Given a visitor at the daily limit, or a day's share that is spent,
    when a read is asked for, then the outcome is `limit_reached`, the
    visitor is told that the limit restarts at 00:00 UTC, and no model is
    called (C-009, C009-20).
  - Given the image model refusing for capacity, when a read is asked for,
    then the outcome is `no_capacity`, and no time is promised.
  - Given any other failure, when the read ends, then the outcome is
    `read_failed`.
- Verified by: test, with a scripted model

#### R-017: One read is one question

- Requirement: The system shall count one read as one question of the
  visitor.
- Why: D-047; OQ-018.
- Acceptance:
  - Given a visitor, when one read is asked for, then exactly one question
    is opened for it (C-009, C009-31), whatever the number of pages.
  - Given a read that would need a seventh counted call, when it is
    reached, then no further call is made and the outcome is `read_failed`.
- Verified by: test
- **Confirmed by the owner** on 2026-12-09 ("Yes, all five"): one read is one
  question (OQ-018).

#### R-018: Only a read calls a model

- Requirement: The system shall call a model only during a read.
- Why: D-047, D-048. Reviewing must cost nothing of the day's allowance.
- Acceptance:
  - Given a visitor who opens the queue, corrects, accepts and rejects,
    when those requests are served, then no model call is made.
  - Given the lookups, the status call and the creation of a draft, when
    they run, then no model call is made.
- Verified by: test

### Review

#### R-020: The document and its extraction side by side

- Requirement: The system shall show a review item as the document and its
  extraction together on one screen.
- Why: G-2.
- Acceptance:
  - Given a review item, when it is opened, then the document's pages and
    every header field and line are visible without leaving the screen.
- Verified by: test

#### R-021: Flags are shown where they apply

- Requirement: The system shall show each flag and each reference problem
  at the field it applies to, in plain words.
- Why: G-2.
- Acceptance:
  - Given an extraction with `unreadable` on `bill_date`, when it is shown,
    then that field is marked and says the value could not be read.
  - Given `totals_inconsistent`, when the item is shown, then the stated
    and the computed totals are shown next to each other.
- Verified by: test

#### R-022: Any field can be corrected

- Requirement: The system shall let the visitor replace the value of any
  header field or line field, add a line and remove a line.
- Why: G-2; OQ-008.
- Acceptance:
  - Given a review item, when the visitor changes a field, then the
    changed value is shown as a correction, and the extracted value can be
    brought back.
  - Given a change to a line or a total, when it is made, then the computed
    totals and `totals_inconsistent` are worked out again.
- Verified by: test

#### R-023: Values are checked for form before acceptance

- Requirement: The system shall offer acceptance only when every required
  field has a value of the form C-007 takes.
- Why: G-3. A request C-007 would refuse as malformed should never be
  sent.
- Acceptance:
  - Given a review item with an empty required field, a date that is not a
    date, a quantity or unit price with more than 2 decimal places, an
    amount with more places than its currency has, a `bill_reference` over
    64 characters, a `description` over 200, or no line or more than 50,
    when it is shown, then acceptance is not offered and the field says
    why.
- Verified by: test

#### R-024: One step accepts

- Requirement: The system shall take the visitor's acceptance in one step,
  with no second confirmation by this system or by `odoo-copilot`.
- Why: G-2; OQ-017, the owner's "One step".
- Acceptance:
  - Given a review item that may be accepted, when the visitor accepts,
    then no further approval is asked for before the draft is requested.
- Verified by: test

#### R-025: An acceptance covers exactly what was shown

- Requirement: The system shall treat an acceptance as covering the values
  shown at that moment, and no others.
- Why: G-2. Nothing leaves the queue without a person having seen it.
- Acceptance:
  - Given an accepted review item, when its draft is requested, then every
    value sent is one that was on the screen when the visitor accepted.
  - Given an accepted review item, when the visitor returns to it, then its
    values can no longer be changed.
- Verified by: test

#### R-026: A rejected item sends nothing

- Requirement: The system shall send nothing to Odoo for a review item the
  visitor rejects or leaves unaccepted.
- Why: G-2.
- Acceptance:
  - Given a rejected review item, or one never accepted, when its life
    ends, then no call to create a draft was made for it.
- Verified by: test

#### R-027: Before step 3, acceptance says no draft is made

- Requirement: While the system does not create drafts, it shall tell the
  visitor at acceptance that nothing is sent to Odoo.
- Why: OQ-016. Step 2 is live before step 3, and must not claim a bill
  exists.
- Acceptance:
  - Given a release without step 3, when a visitor accepts, then the item
    shows as accepted, with a sentence that no record is created in this
    release.
- Verified by: test

#### R-028: The queue shows each document's state

- Requirement: The system shall show the visitor the fixed set as a list,
  with each document's state for this visitor: not read, waiting for
  review, accepted, rejected or expired.
- Why: G-2.
- Acceptance:
  - Given a visitor who has read one document and accepted another, when
    the list is shown, then each of the two shows its state and every other
    document shows as not read.
- Verified by: test

#### R-029: A review item lives at most 24 hours

- Requirement: The system shall let a review item be reviewed and accepted
  for at most 24 hours after its read, and not afterwards.
- Why: D-049 as amended for this project: a visitor's corrections are kept
  only as long as the review item lives.
- Acceptance:
  - Given a review item read more than 24 hours ago, when the visitor opens
    it, then it shows as expired, with none of its values.
  - Given an expired item, when its acceptance is sent anyway, then it is
    refused and nothing is requested from Odoo.
  - Given a backend restarted since the read, and nothing about the item
    stored on a server, when an acceptance arrives 24 hours and one minute
    after the read, then it is refused.
- Verified by: test
- Needs: as R-043.
- **Confirmed by the owner** on 2026-12-09 ("Yes, all five"): 24 hours (OQ-023).

### The draft in Odoo

These apply from step 3.

#### R-030: References are looked up before acceptance

- Requirement: The system shall look up the vendor, each tax rate and the
  currency of a review item in the intake database before it offers
  acceptance.
- Why: G-3; OQ-004. The reviewer should see "vendor not found" in the
  queue, not as a refusal afterwards.
- Acceptance:
  - Given a review item with a `vendor_vat`, when it is looked up, then the
    vendor is the one with exactly that VAT number.
  - Given a review item without a `vendor_vat`, when it is looked up, then
    the vendor is the one whose whole name equals `vendor_name`.
  - Given a corrected vendor, tax rate or currency, when the correction is
    made, then the lookup is made again.
- Verified by: test, against C-007's fake

#### R-031: A vendor that is not found blocks acceptance

- Requirement: The system shall not offer acceptance while the vendor has
  `vendor_not_found` or `vendor_ambiguous`.
- Why: OQ-004; non-goal "creating vendors".
- Acceptance:
  - Given a vendor no lookup finds, when the item is shown, then
    `vendor_not_found` is shown and acceptance is not offered.
  - Given a name that two vendors share and no VAT number, when the item is
    shown, then `vendor_ambiguous` is shown and acceptance is not offered.
  - Given either, when the visitor corrects the vendor to one that exists,
    then acceptance is offered.
- Verified by: test, against C-007's fake

#### R-032: An unknown tax or currency blocks acceptance

- Requirement: The system shall not offer acceptance while a line has
  `tax_not_found` or the item has `currency_not_active`.
- Why: G-3; C-007, C007-11 and C007-14.
- Acceptance:
  - Given a line whose `tax_rate` matches no purchase tax the lookup lists,
    when the item is shown, then `tax_not_found` is shown on that line and
    acceptance is not offered.
  - Given a line with a `tax_rate` of 0 and no purchase tax at that rate,
    when the draft is requested, then the line is sent with no tax.
  - Given a currency the lookup does not list, when the item is shown, then
    `currency_not_active` is shown and acceptance is not offered.
- Verified by: test, against C-007's fake

#### R-033: Inconsistent totals do not block acceptance

- Requirement: The system shall offer acceptance for an item flagged
  `totals_inconsistent`, and send the stated totals with it.
- Why: C-007 reports a mismatch and never refuses for it (C007-9). The
  reviewer decides.
- Acceptance:
  - Given an item flagged `totals_inconsistent` and otherwise acceptable,
    when the visitor accepts, then the draft is requested with the stated
    totals, and the result's `totals_match` is shown.
- Verified by: test, against C-007's fake

#### R-034: One draft vendor bill for each acceptance

- Requirement: The system shall request, for each acceptance, one draft
  vendor bill with its lines, holding the accepted values.
- Why: G-3; OQ-004.
- Acceptance:
  - Given an acceptance, when the draft is requested, then one call to
    `create_draft_vendor_bill` carries the vendor's id, the bill reference,
    the dates, the currency, every line with the ids of its taxes, the
    stated totals and the document's id as `source_document`.
  - Given a second visitor who accepts the same document, when the draft is
    requested, then a second draft is created.
- Verified by: test, against C-007's fake

#### R-035: The acceptance travels with the request

- Requirement: The system shall send with each request the review item's
  id as the idempotency key, and the acceptance as the role
  `demo_visitor`, that id and the time.
- Why: OQ-017; C-007, C007-9 and C007-10.
- Acceptance:
  - Given a request to create a draft, when it is inspected, then
    `idempotency_key` equals `acceptance.review_item`, and the request
    holds no name and no network address.
- Verified by: test

#### R-036: The visitor sees what Odoo created

- Requirement: The system shall show, after a draft is created, the bill
  as Odoo holds it.
- Why: G-3. Odoo is not published, so a link would lead nowhere.
- Acceptance:
  - Given a created draft, when the result is shown, then it states the
    vendor, the reference, the dates, the currency, the lines, Odoo's
    computed totals, whether they match the stated ones, and the state
    `draft`.
- Verified by: test, against C-007's fake

#### R-037: Odoo is reached only through C-007

- Requirement: The system shall reach Odoo only through the five tools of
  C-007.
- Why: D-015, D-016; the non-goals on Odoo.
- Acceptance:
  - Given the deployed service, when its outgoing calls are listed, then
    the only address of the cluster it calls is C-007's, and the only tools
    it calls are C-007's five.
- Verified by: test

#### R-038: A refusal is shown for what it is

- Requirement: The system shall show the visitor each refusal of C-007 by
  its meaning, and never show a refused request as a created draft.
- Why: G-2, G-3.
- Acceptance:
  - Given `vendor_unknown`, `tax_unknown` or `currency_inactive`, when it
    is received, then the lookups are made again, the field is flagged, and
    the item returns to review.
  - Given `validation_error` or `invalid_request`, when it is received,
    then the item shows that Odoo did not take the record, with the code.
  - Given `not_approved` or `duplicate_key`, when it is received, then the
    item shows a fault, and no retry is offered.
  - Given `period_limit`, when it is received, then the item shows that the
    demo holds no more drafts until its next reset, with that time.
  - Given `odoo_unreachable`, when it is received, then the item shows that
    Odoo cannot be reached now and may be sent again later.
- Verified by: test, against C-007's fake

#### R-039: An unknown outcome can be settled by sending again

- Requirement: The system shall, after `timeout` or no answer at all, show
  the outcome as not known and offer to send the same request again.
- Why: C-007, C007-17 and C007-21.
- Acceptance:
  - Given a request with no answer within 35 seconds, when the wait ends,
    then the item shows that it is not known whether the draft exists.
  - Given such an item, when the visitor sends it again, then the request
    has the same idempotency key and the same values.
  - Given a first request that did create the draft, when it is sent
    again, then the result is shown as that draft, not as a second one.
  - Given a reset of the intake database between the two, when it is sent
    again, then the draft Odoo now creates is shown as created.
- Verified by: test, against C-007's fake

#### R-040: Nothing is retried in the background

- Requirement: The system shall send a request to create a draft only when
  a visitor accepts or asks to send again.
- Why: D-041. The backend sleeps when idle and runs no timer.
- Acceptance:
  - Given an item with an unknown or refused outcome, when no visitor acts,
    then no request is sent for it.
- Verified by: test

#### R-041: The visitor sees whether Odoo can be reached before accepting

- Requirement: The system shall show, on a review item, whether a draft
  can be created now.
- Why: G-6; D-036.
- Acceptance:
  - Given `intake_status` reporting that Odoo cannot be reached, or no
    answer from the cluster, when a review item is shown, then it says
    that the step into Odoo is offline, and acceptance sends nothing.
  - Given the same, when a visitor reads and corrects, then both still
    work.
- Verified by: test, against C-007's fake

#### R-042: The visitor is told when the draft is removed

- Requirement: The system shall show, with a created draft, the time of
  the intake database's next reset as the time the draft is removed.
- Why: G-6. A visitor should not expect the draft to last.
- Acceptance:
  - Given a created draft, when it is shown, then it states `next_reset`
    from `intake_status`.
- Verified by: test, against C-007's fake

#### R-043: A draft is requested only for an item the system issued

- Requirement: The system shall request a draft only for a review item it
  issued from a read and that has not expired.
- Why: C-007 calls no model, so D-047 does not bound it. Tying each draft
  to a read holds one visitor to ten drafts a day, and keeps one caller
  from filling the 300 bills of a reset period (C007-22).
- Acceptance:
  - Given an acceptance that names an id the system did not issue, when it
    arrives, then it is refused and C-007 is not called.
  - Given an acceptance for a document other than the one the item was
    issued for, when it arrives, then it is refused.
  - Given an issued id changed in any one character, when an acceptance
    with it arrives, then it is refused.
  - Given a backend restarted since the read, when each of the three is
    tried, then each is still refused, and a true id is still accepted,
    with nothing about any item stored on a server (R-060).
- Verified by: test
- Needs: a secret of the backend, so that an id can itself prove where it
  came from, for which document and when. It is one more key of the service
  on Railway, in `platform`'s key record, made by the owner. It is never
  held by CI or an eval run, which use a test value.

## Quality requirements

#### R-050: Documents read fully right

- Requirement: The share of eval documents without a planted problem whose
  every header field and line field equals the record's, with no flag
  raised, shall be at least the threshold in the eval plan.
- Why: G-4; OQ-007, "documents fully correct".
- Acceptance: the eval run counts the cases that pass. The result is
  published with every run from `main`.
- Verified by: eval
- Needs: an addition to C-005 for extracted fields (OQ-021, P-004).

#### R-051: Planted problems are flagged

- Requirement: The share of eval documents with a planted flag whose
  extraction carries that flag on that field shall be at least the
  threshold in the eval plan.
- Why: G-4; OQ-007, "problems correctly flagged".
- Acceptance: as R-050. A case passes when the planted flag is raised
  where the record marks it; other fields are not scored in these cases.
- Verified by: eval
- Needs: as R-050.

#### R-052: Accuracy by field is published

- Requirement: The share of eval documents in which each field equals the
  record's shall be published for each header field and each line field,
  for every run from `main`.
- Why: G-4, G-5; OQ-007, "fields correct". It gates nothing: it shows
  where the reading is weak.
- Acceptance: for each run, one figure for each field, with the number of
  documents it was counted on.
- Verified by: eval
- Needs: a way to publish a figure per field (OQ-021, P-004).

#### R-053: An eval run stays inside its allowance

- Requirement: One eval run shall use at most 1,000 Workers AI units and 5
  OpenRouter requests.
- Why: D-061.
- Acceptance: the run's published usage. If the first run does not fit,
  the number of cases goes down, never the checks (OQ-025).
- Verified by: eval

#### R-054: The scoring uses no model

- Requirement: Every eval case shall be scored by the fixed comparison of
  the glossary's "equal", with no judge model.
- Why: G-4; OQ-007.
- Acceptance: the result lists no judge.
- Verified by: eval

#### R-055: A read ends within 120 seconds

- Requirement: A read shall end in an outcome within 120 seconds of the
  request, measured at the backend.
- Why: G-6. A visitor should not wait without an answer.
- Acceptance: a read still running at 120 seconds ends as `read_failed`.
  While a read runs, the visitor sees that the document is being read and
  that it can take up to two minutes, and the rest of the queue stays
  usable. The median and the 95th percentile are among the operating
  numbers (R-073).
- Verified by: test, and monitoring
- **Confirmed by the owner** on 2026-12-09 ("Yes, all five"): 120 seconds, an
  estimate, not measured.

#### R-056: Memory stays within the stated budget

- Requirement: The backend's highest memory use shall stay within the
  budget stated in its project description, 192 MB.
- Why: D-041.
- Acceptance: the figure the service reports (C-002, C002-17), against the
  budget.
- Verified by: monitoring
- **Confirmed by the owner** on 2026-12-09 ("Yes, all five"): 192 MB, a starting
  value, not measured (OQ-024).
  Railway's budgets together may be at most 512 MB, and 288 MB are stated
  by other services today.

#### R-057: Nothing is paid for

- Requirement: The system shall use no service, model or plan that adds a
  cost.
- Why: D-020, D-044.
- Acceptance: the project description names only Vercel, Railway inside
  the plan's included credit, and platform's library.
- Verified by: test

## Safety and data requirements

#### R-060: The service keeps nothing between requests

- Requirement: The system shall keep no extraction, no correction and no
  review item on its servers after the request that carried it has ended.
- Why: D-041, D-049.
- Acceptance:
  - Given the deployed service, when its description is read, then it has
    no database and no volume.
  - Given a restart of the backend between a read and its acceptance, when
    the visitor accepts, then the acceptance works.
- Verified by: test
- **Confirmed by the owner** on 2026-12-09 ("Yes, all five"): the first of the two
  ways of OQ-023, nothing kept on this project's servers.

#### R-061: Corrections live in the visitor's own browser, and in the draft

- Requirement: The system shall hold a visitor's corrections only in that
  visitor's browser, for the life of the review item, and in the request
  that creates the draft.
- Why: D-049 as amended for this project.
- Acceptance:
  - Given a review item with corrections, when the browser is closed and
    opened again within the item's 24 hours, then the item and its
    corrections are still there.
  - Given an accepted, rejected or expired review item, when the browser's
    stored data is read, then it holds none of that item's values.
  - Given a created draft, when the intake database is reset, then the
    corrections it held are gone with it. That is C-008's reset, not this
    system's.
- Verified by: test
- **Confirmed by the owner** on 2026-12-09 ("Yes, all five"): as R-060.

#### R-062: No text in logs or telemetry

- Requirement: The system shall write no extracted value, no correction
  and no prompt or answer text to a log, a trace or a metric in
  production.
- Why: D-049; C-002, C002-16.
- Acceptance:
  - Given a read, a correction, an acceptance and a refusal in production
    mode, when everything the service emitted is searched, then it holds
    field names, codes, counts and durations, and none of the values.
- Verified by: test

#### R-063: The visitor's address goes only to the model library

- Requirement: The system shall pass a visitor's network address only to
  platform's library, for counting the question, and nowhere else.
- Why: D-047; C-002, C002-15; C-009, C009-22.
- Acceptance:
  - Given a read and an acceptance, when everything emitted and every
    request sent to C-007 is searched, then no network address of a visitor
    appears.
- Verified by: test

#### R-064: Keys stay out of everything written

- Requirement: The system shall write no key to a log, to telemetry, to an
  eval output or to this repository.
- Why: D-070; C-007, C007-3.
- Acceptance:
  - Given the eval run and the tests in CI, when their environment is
    listed, then C-007's key is not in it: they use the fake.
  - Given the eval entry point's output, when it is searched, then it
    holds no key and no network address.
- Verified by: test

#### R-065: Every model call goes through platform's library

- Requirement: The system shall make every model call through platform's
  library, and name no model in production.
- Why: D-003, D-050, D-053; C-009.
- Acceptance:
  - Given the service's code, when its outgoing calls are listed, then no
    model provider is called directly.
  - Given production mode, when a read runs, then no call names a model.
- Verified by: test

#### R-066: Eval material is synthetic

- Requirement: The eval set and everything an eval run publishes shall
  hold only the fixed set's synthetic material.
- Why: D-049, D-060. A published result shows each case in full.
- Acceptance:
  - Given the eval set, when its cases are listed, then each names a
    document of the fixed set.
- Verified by: test

#### R-067: The visitor is told what is kept before typing

- Requirement: The system shall tell the visitor, on the review screen and
  before the first correction can be typed, what happens to what they
  type, and ask them to type no personal details.
- Why: D-049. A correction is the one thing a visitor types here.
- Acceptance:
  - Given a review item, when it is opened, then a notice next to the
    fields says that corrections stay in this browser for at most 24 hours,
    that an accepted item's values go into a draft in a demo Odoo which is
    emptied every night, and that personal details should not be typed.
  - Given a release without step 3, when the notice is shown, then it says
    that nothing the visitor types leaves the browser.
- Verified by: test

## Operations requirements

#### R-070: The project describes itself for deployment

- Requirement: The system shall describe its backend for Railway and its
  review app for Vercel as C-001 asks, with a backend that sleeps when idle
  and has no volume and no database.
- Why: G-6; D-041; OQ-014, OQ-015.
- Acceptance:
  - Given the project descriptions, when platform's tool checks them, then
    they are accepted.
- Verified by: test
- Needs: a change to C-001, which today describes one service with one
  target per project, and a way to deploy to Vercel, which `platform` has
  not built. `platform` proposes a second description file for the second
  service, each with its own target, budget and keys, and puts it to the
  owner with a decision record once this spec is approved (OQ-011 (b)).
  Until then neither service is deployed, which holds back step 2, not
  step 1.

#### R-071: A failed test or eval run blocks the deploy

- Requirement: The system shall not be deployed from a commit whose tests
  failed or whose eval run is under a threshold in force.
- Why: G-4; D-033.
- Acceptance:
  - Given an eval run under a threshold, when the gate ends, then nothing
    is deployed and the result is still published.
- Verified by: the gate's own run

#### R-072: Every request is traced

- Requirement: The system shall send a trace for every request, and its
  logs and metrics, as C-002 asks.
- Why: G-6.
- Acceptance:
  - Given a read in production mode, when its telemetry is collected, then
    it holds one trace with one span for each model call.
- Verified by: test

#### R-073: Operating numbers are recorded

- Requirement: The system shall record, as counts and durations without
  any text:
  - reads, by outcome;
  - the time of a read;
  - review items accepted and rejected;
  - accepted items with at least one correction, and corrections by field
    name;
  - drafts requested, by result or refusal code;
  - the backend's highest memory use.
- Why: G-6, "it publishes its own operating numbers; which ones is for the
  spec".
- Acceptance:
  - Given one read, one correction of `bill_date` and one acceptance, when
    the metrics are collected, then each appears once, and the correction
    appears under the name `bill_date` with no value.
- Verified by: test

#### R-074: Operating numbers are published

- Requirement: The operating numbers of R-073 shall be published on the
  site.
- Why: G-6.
- Acceptance: the site shows them with the period they cover.
- Verified by: monitoring
- Needs: C-012, which has no file yet, or another way agreed with
  `platform` and `site` (OQ-024). Until then they are recorded and not
  published.

#### R-075: What changed in the evals is disclosed

- Requirement: The system shall keep `doc-intake/evals/DISCLOSURES.md`,
  listing every change to its eval set, its checks or its thresholds made
  after results were read.
- Why: G-5; C-016.
- Acceptance:
  - Given a change to a case or a threshold after a published run, when
    the pull request is read, then the file has a line for it.
- Verified by: review

#### R-076: The demo is reached from the site

- Requirement: The review queue shall be reachable by a link from the
  project's page on the site.
- Why: G-6; D-075.
- Acceptance: the link exists and opens the queue.
- Verified by: monitoring
- Needs: the site's slice for demos, and the contract entry D-075 leaves
  for it.

#### R-077: What was tried is written down

- Requirement: The project shall record each way of reading a document it
  tried, with the eval figures it reached, whether kept or dropped.
- Why: G-7, "including what was tried and did not work".
- Acceptance:
  - Given a way of reading that was measured and dropped, when `docs/` is
    read, then a decision record names it with its figures.
- Verified by: review

## Interfaces

| Contract | Role | State | Note |
| --- | --- | --- | --- |
| C-001 Deployment | Consumer | Active | R-070. Two services need a change to C-001 and a Vercel deploy, proposed by `platform` (OQ-011 (b)). The backend's keys: the library's, the telemetry header, C-007's key, and the secret of R-043 |
| C-002 Telemetry | Consumer | Active | R-062, R-063, R-072, R-073. Nothing asked to change |
| C-005 Eval run | Consumer | Active | Needs an output kind and checks for extracted fields (OQ-021, P-004). Not yet asked of `evals` beyond this proposal |
| [C-007 Draft record creation](../odoo-copilot/contracts/c-007-draft-record-creation.md), version 0.3 | Consumer | Proposed | R-030 to R-043. This spec refers to it as it stands and asks no change. This approved spec refers to it, so under D-069 it becomes Active; the register is changed by the coordinating session |
| [C-008 Odoo demo definition](../odoo-copilot/contracts/c-008-odoo-demo-definition.md), version 0.3 | Not a party. Supplies the seed file of C008-9a | Proposed | R-006. The rounding and decimal places of C008-9 are what R-014 and R-023 follow |
| C-009 Model access | Consumer | Active | R-016 to R-018, R-063, R-065. Image input: see "What this spec rests on" (C009-6; OQ-011) |
| C-010 Eval result | Through `evals` | Active | R-052 needs a figure per field to be published (OQ-021) |
| C-011 Database access | Not used | Active | No consumer: nothing is kept on this project's servers (R-060; OQ-023, confirmed by the owner). P-005 is withdrawn |
| C-012 Published numbers | Through `platform` | Proposed, no file | R-074 (OQ-024) |
| C-013 Reachability signal | Not used | Proposed | The backend is not on the home server. Whether Odoo can be reached comes from C-007's `intake_status` (R-041) |
| C-016 Eval disclosures | Provider | Active | R-075 |

## Production allowance

Estimates, not measured. For the owner to see before approving.

- **One read** is one question and one or two calls with an image. What an
  image call costs in units is not known (OQ-025).
- **Production's share** is 60 percent of each day's free allowance, shared
  by every demo (D-048). `ask-boris` is live on it, and `odoo-copilot` is
  being built. How it is split is decided again before a second demo goes
  live (D-068).
- **Only Workers AI counts.** A request with an image has no fallback, so
  when that share is spent, reading stops for the day and the visitor is
  told so (R-016). Reviewing, accepting and the draft cost nothing (R-018).

## Eval plan

The eval set lives in `doc-intake/evals/` and is run by the shared harness
(C-005). Every check is a fixed comparison; no judge is used.

The plan rests on an addition to C-005 that is not yet agreed (OQ-021,
P-004): an output kind for extracted fields, a check that the fields equal
the expected ones, and a check that a flag is raised on a field. Until it
is agreed, this eval set cannot run.

### What the eval set measures, and what tests prove

- **Eval cases** measure what only a real model shows: whether a document
  is read right (R-010, R-050), and whether an unreadable or missing value
  is flagged and not guessed (R-012, R-013, R-051).
- **Tests, with a scripted model or none,** prove what code decides:
  computed totals and their flag (R-014), the outcomes (R-015, R-016), the
  counting (R-017, R-018), the review rules, the reference problems and
  everything on the path to Odoo.

No eval case calls C-007.

### The cases

| Requirement | Cases | What a case holds | A case passes when |
| --- | --- | --- | --- |
| R-050 | 9 | A document without a planted problem: 3 PDFs with a text layer, 3 scans, 3 degraded scans, one of each layout | every header field and line field equals the record's, and no flag is raised |
| R-051 | 3 | A document with one planted flag: one `unreadable`, one `missing`, one `totals_inconsistent` | that flag is raised where the record marks it |

R-052's figures are counted over the 9 cases of R-050.

### Thresholds in force

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-050 | 9 | 5 |
| R-051 | 3 | 2 |

12 cases. **Confirmed by the owner** on 2026-12-09 ("Yes, all five"), OQ-022.
Nothing has been measured, so these
are a first gate, set low on purpose. They catch a reading that breaks,
not one that is merely weak. They are raised by a spec change the owner
approves once the first runs are measured, and each such change gets its
line in the disclosures (R-075).

What this gate lets through: R-051 has one case for each of the three
flags and passes at 2 of 3. So one kind of flag can fail on every run and
the gate still passes. The published result shows each case, so it is
visible, but it does not block. Once the first runs are measured, each
flag kind that the reading can manage is marked must-pass in the eval set
by the same kind of spec change.

### What one run costs

Not known. Twelve reads at one or two image calls each must fit in 1,000
units (R-053). If an image call costs about what a medium text call costs,
about 45 units, twelve reads use about 540 to 1,080. The first run is the
measurement (OQ-025). If it does not fit, the number of cases goes down.

A run also draws on development's share of each day's allowance, about
4,000 units, which every project's eval runs share (D-048, D-061). A run of
`ask-boris` uses about 260 units and one of `odoo-copilot` an estimated
720. With this project's 540 to 1,080 beside them, a day with a few merges
across the three projects can use the share up, and the eval runs after
that fail for lack of allowance until 00:00 UTC. Nothing in this spec
prevents that.

### Where results are published

On the site's eval pages, from `main`, with their history (D-060), and with
this project's disclosures beside them (C-016).

## Out of scope

- Any document a visitor supplies, and any document that is not a supplier
  invoice in English.
- Handwriting.
- Invoices whose prices include tax. C-007 takes prices before tax only.
- Line discounts. C-007 carries none.
- Showing where on the page a value was read.
- A recorded extraction shown when the model cannot be reached.
- Creating or changing a vendor, a tax, a currency or a product.
- Confirming, posting, paying, changing or deleting a bill.
- Attaching the document to the bill.
- Accounts for visitors, and a queue shared between visitors.
- Choosing the model, the gateway, the limits or their counting.
- The Odoo demo, its seed job and its reset.

## Traceability

Nothing is built yet. Each requirement is proven by what its "Verified by"
line names.

| Requirement | Test or eval case | Status |
| --- | --- | --- |
| R-001 to R-006 | tests | Not built |
| R-010, R-014 | eval cases and tests | Not built |
| R-011, R-015 to R-018 | tests | Not built |
| R-012, R-013 | eval cases | Not built |
| R-020 to R-029 | tests | Not built |
| R-030 to R-043 | tests, against C-007's fake | Not built |
| R-050 to R-054 | the eval run | Not built; waits for OQ-021 |
| R-055 to R-057 | tests, monitoring | Not built |
| R-060 to R-067 | tests | Not built |
| R-070 to R-077 | tests, the gate, monitoring, review | Not built |

## Open questions

See OPEN_QUESTIONS.md.

### Choices the owner confirmed

Put to the owner in the `doc-intake` session's chat on 2026-12-09 and
confirmed with "Yes, all five". The approval of this spec on the same day
includes them.

- **OQ-023, where a visitor's corrections are kept:** nowhere on this
  project's servers (R-060, R-061), and a review item lives 24 hours
  (R-029).
- **OQ-022, the eval cases and thresholds:** 12 cases, 5 of 9 and 2 of 3.
- **OQ-018, one read is one question** (R-017).
- **OQ-024, the memory budget:** 192 MB (R-056).
- **The time limit of a read:** 120 seconds (R-055).

### What this spec rests on

Every read sends a page as an image through `platform`'s library (C-009).

- **Seen:** on 2026-12-04, in development, a call with an image through
  the library was answered by the image model (`platform`'s
  OPEN_QUESTIONS.md, OQ-027, the note on the first live calls).
- **Not seen:** a full page of an invoice, at a size that can be read;
  which forms of an image's address are accepted; what a refusal for quota
  looks like. C-009 still marks image input as unconfirmed (C009-6).
- **Asked of `platform`:** to confirm these with a page of a synthetic
  invoice (OQ-011).
- **If the answer is no:** no scan can be read. What is left is PDFs with a
  text layer, read as text, which is less than goal G-1 of the approved
  brief. That would be a change to the brief for the owner to decide, and
  this spec would be cut down to it before any design. Nothing is built on
  this point before it is confirmed.

### Other projects' agreements, which do not block approval

- **OQ-021, P-004:** the addition to C-005 and C-010 for extracted fields,
  with `evals`.
- **OQ-011:** with `platform`: a change to C-001 for two services and a
  Vercel deploy, which `platform` puts to the owner after this spec is
  approved; one more key for the backend (R-043), agreed.
- **OQ-026:** the form of an invented VAT number, with `odoo-copilot`.
- **OQ-024:** how operating numbers are published, with `platform` and
  `site`.
- **OQ-025:** what an image call costs, measured by the first run.
- **D-075:** the link from the site, in the site's slice for demos.
- **D-022:** when the build may start. It does not bear on this spec.

For the design: OQ-019, how a document is read; the contents of the seed
file and of the fixed set (OQ-020).

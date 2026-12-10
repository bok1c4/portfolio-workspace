# C-007: Draft record creation

How `doc-intake` creates a draft vendor bill in its own database of the
Odoo demo, through `odoo-copilot`'s MCP server, and what it can look up
first.

- Contract: C-007, "Draft record creation through the MCP server's write
  tools" (../../shared/CONTRACTS.md)
- Version: 1.0, the same text as 0.3 (Versioning: "On becoming Active, it is `1.0`")
- Status in the register: **Active**, since 2026-12-09 (D-069): `doc-intake`'s
  approved spec refers to it (PR 347), and the register says so (PR 359).
  Written by `odoo-copilot` at the owner's word on 2026-12-09 ("start the
  C-007 and C-008 contract files"). It rests on R-080 to R-096 of
  ../SPEC.md, approved on 2026-12-09.
- Amended: 2026-12-09, version 1.0, on becoming Active. The text is that
  of 0.3; only the number changes, as this file's Versioning section says
  ("On becoming Active, it is `1.0`"). `doc-intake`'s approved spec refers
  to 0.3, which is the same text. Approved by the owner
  in this project's chat on 2026-12-09 ("Approve 1.0, push").
- Amended: 2026-12-09, version 0.3, after the coordinating session's review:
  - a ceiling of bills per reset period, with the code `period_limit`
    (R-097, S-5);
  - `validation_error`'s message scrubbed.
- Amended: 2026-12-09, version 0.2, after `doc-intake`'s check of version
  0.1. Made exact:
  - the transport and the protocol revision;
  - decimal places;
  - tax rounding;
  - malformed requests;
  - no answer at all;
  - the data file;
  - the smaller points.

  Two codes wait for amendment S-1 to SPEC.md R-091.
- A point nobody has settled says **pending**, with the question that holds
  it.

## Purpose

`doc-intake` turns a supplier invoice into structured data, and a person
reviews and accepts it. This contract is the one way that accepted data
becomes a record in Odoo (D-016). It also covers the lookups `doc-intake`
needs before a reviewer accepts, and the status call that tells it whether
Odoo can be reached.

## Provider and consumers

- **Provider:** `odoo-copilot`, through its MCP server.
- **Consumer:** `doc-intake`, its backend acting as an MCP client.
- No other consumer. A key issued under this contract reaches only the tools
  below, and only in `doc-intake`'s database (C007-4).

## Requirements carried

`odoo-copilot`: R-080 to R-096, R-011, R-044, R-050, R-051 and R-053. For
`doc-intake`: its G-3, OQ-004 and OQ-017. Its spec is not written yet.

## Out of scope

- What `doc-intake` extracts and how, and its review queue.
- Confirming, posting or paying a bill. Changing or deleting one after it is
  created.
- Creating vendors, taxes, currencies or products (C007-13).
- Any other record type. A second one is a contract change.
- The seed data of `doc-intake`'s database. That is C-008, from a data file
  `doc-intake` supplies (R-092).

## Words used here

- **Server:** `odoo-copilot`'s MCP server.
- **Intake database:** `doc-intake`'s database of the shared Odoo instance
  (D-004).
- **Review item:** one document's extraction in `doc-intake`'s queue, which
  a person accepted.
- **Key:** the bearer key issued to `doc-intake` under this contract.
- **Amount:** a decimal written as a string, `"1234.50"`, with as many
  places as the currency uses. Never a float.
- **Quantity** and **unit price:** decimals written as strings, with at
  most 2 places (C-008's settings). They are not amounts of money.
- **Date:** `YYYY-MM-DD`. **Time:** `YYYY-MM-DDTHH:MM:SSZ`, in UTC.

## Rules

### Reaching the server

- **C007-1** The server speaks the Model Context Protocol, revision
  `2025-06-18` or a later one both sides support, over its Streamable HTTP
  transport. A call may stand alone: a client that slept may initialize,
  call one tool and end. No session is kept between calls, and none is
  needed. The address is `https://<backend address>/mcp`,
  where the backend address is the one public address of `odoo-copilot` on
  the cluster: `copilot.bok1c4.com`, confirmed by the owner on 2026-12-09
  ("Yes to all three"). So the address is
  `https://copilot.bok1c4.com/mcp`.
- **C007-2** Every request carries `Authorization: Bearer <key>`. A request
  without a key, or with a key the server does not know, is refused before
  any tool runs (R-044).
- **C007-3** The owner makes the key. On the cluster it is a sealed secret
  in `platform`'s key record. At `doc-intake` it is a secret of its Railway
  service. It never appears in a log, telemetry, an eval output or this
  repository (D-070). CI and eval runs never hold it; they use the fake
  (C007-20).
- **C007-4** With this key, `tools/list` shows exactly the five tools of
  C007-5 to C007-9, and every call acts on the intake database only. A call
  to any other tool is refused, and no argument can name another database
  (R-087).

### The tools

Every tool returns its result as the tool result's structured content, a
JSON object of the shape given. A refusal is a result with
`"ok": false` and a `code` from C007-14, never a protocol error. A protocol
error means the call did not reach the tool.

- **C007-5 `lookup_vendors`.** Lists the vendors of the intake database
  (R-080).
  - Arguments: `vat` (string, optional), matched exactly, and `name`
    (string, optional), matched as the whole name, ignoring case. With
    neither argument, it returns all.
  - Result: `{"ok": true, "vendors": [{"id": int, "name": str, "vat": str |
    null}]}`.
- **C007-6 `lookup_purchase_taxes`.** Lists the purchase taxes of the intake
  database that may be used here.
  - Arguments: none.
  - Result: `{"ok": true, "taxes": [{"id": int, "name": str, "rate":
    amount, "price_include": false}]}`. Only taxes not included in price are
    listed (C007-11).
- **C007-7 `lookup_currencies`.** Lists the active currencies of the intake
  database.
  - Arguments: none.
  - Result: `{"ok": true, "currencies": [{"code": str, "decimals": int}]}`.
    `code` is the ISO 4217 code, `"EUR"`.
- **C007-8 `intake_status`.** Says whether the intake database can be used
  now, and when it is next reset (R-094, R-095). It answers without the
  indexes and without a model.
  - Arguments: none.
  - Result: `{"ok": true, "odoo_reachable": bool, "next_reset": time,
    "early_reset_due": bool}`. `next_reset` is the next reset of either
    kind, so it is the early one when that comes first.
- **C007-9 `create_draft_vendor_bill`.** Creates one vendor bill in state
  draft, with its lines (R-081).
  - Arguments:

    | Field | Type | Required | Meaning |
    | --- | --- | --- | --- |
    | `idempotency_key` | string, at most 64 characters | yes | The review item's id. One per accepted review. Must equal `acceptance.review_item` |
    | `acceptance` | `{"role": "demo_visitor", "review_item": str, "accepted_at": time}` | yes | Who accepted, as a role and the review item, and when. Never a name or a network address (R-086) |
    | `source_document` | string, at most 64 characters | yes | `doc-intake`'s document id, stored on the bill (R-085) |
    | `vendor_id` | int | yes | From `lookup_vendors` |
    | `bill_reference` | string, at most 64 characters | yes | The supplier's invoice number |
    | `bill_date` | date | yes | |
    | `due_date` | date | no | Without it, Odoo's payment terms for the vendor apply |
    | `currency` | string | yes | A code from `lookup_currencies` |
    | `lines` | list, 1 to 50 | yes | Each: `description` (string, at most 200), `quantity` (quantity), `unit_price` (unit price, before tax), `tax_ids` (list of int from `lookup_purchase_taxes`, may be empty). No discount is carried |
    | `stated_totals` | `{"untaxed": amount, "tax": amount, "total": amount}` | no | The totals the document states (R-084) |

  - Result when created:

    ```json
    {"ok": true, "created": true, "bill": {
      "id": 123, "state": "draft", "vendor_id": 7, "vendor_name": "...",
      "bill_reference": "...", "bill_date": "2026-11-28", "due_date": "2026-12-28",
      "currency": "EUR", "source_document": "...",
      "lines": [{"description": "...", "quantity": "2", "unit_price": "40.00",
                 "tax_ids": [3], "subtotal": "80.00"}],
      "computed_totals": {"untaxed": "80.00", "tax": "16.00", "total": "96.00"},
      "totals_match": true},
     "audit_entry": "..."}
    ```

    `totals_match` is `null` when no `stated_totals` were sent. Otherwise it
    is `true` only when all three are equal. A mismatch never refuses the
    write: it is reported (R-084). Odoo rounds tax per line in the intake
    database (C-008), so a consumer that checks totals rounds the same way.

### What the server does

- **C007-10** Only the reviewer's acceptance approves the write. The server
  shows no approval of its own, refuses a request without `acceptance`
  (`not_approved`), and records the acceptance in its audit log as the
  approval (the owner's "One step", OQ-026; R-050, R-086).
- **C007-11** `unit_price` is before tax, and only taxes with
  `price_include: false` are accepted. A tax id that is not among those of
  C007-6 is refused with `tax_unknown`.
- **C007-12** A draft is created even when a draft with the same vendor and
  `bill_reference` exists. Many visitors accept the same demo invoice
  (R-082).
- **C007-13** The server never creates or changes a vendor, tax, currency or
  product, and never confirms, posts or pays a bill. A refused request
  writes nothing (R-091).
- **C007-14** Refusal codes, each with a `message` in plain words:

  | Code | When |
  | --- | --- |
  | `vendor_unknown` | `vendor_id` is not a vendor of the intake database |
  | `tax_unknown` | A tax id is not one of C007-6 |
  | `currency_inactive` | `currency` is not one of C007-7 |
  | `validation_error` | Odoo refused the record; `message` holds Odoo's text, scrubbed of any key and of Odoo's internal address (R-115) |
  | `period_limit` | The intake database already holds 300 bills made through this contract since its last reset. Nothing is written (R-097, S-5) |
  | `not_approved` | `acceptance` is missing or incomplete |
  | `duplicate_key` | The key was used before with different content (C007-15) |
  | `timeout` | The call could not finish in 30 seconds (C007-17) |
  | `odoo_unreachable` | Odoo cannot be reached now, including during a reset of the intake database (S-1) |
  | `invalid_request` | The request breaks this contract's shapes: a missing field, a bad date, amount, quantity or unit price, 0 or more than 50 lines, a string too long, or an `idempotency_key` unequal to `acceptance.review_item`. Nothing reaches Odoo (S-1) |

- **C007-15** A request whose `idempotency_key` the server has seen, with
  the same content, gets the first result again, with `"created": false`.
  The same key with different content is refused with `duplicate_key`.
  "Same content" means every argument but `acceptance.accepted_at` is equal.
- **C007-16** The server remembers a key until the reset of the intake
  database that removes the bill, then forgets it (R-083). After a reset,
  the same key creates a new bill.
- **C007-17** Every call is answered within 30 seconds. A call that cannot
  finish in time is answered with `timeout`, and a retry with the same key
  then returns the first result if the bill was created (R-096).
- **C007-18** No model is called for any tool of this contract, so no call
  counts against a visitor's limit (R-088; D-047).
- **C007-19** Ids from C007-5 to C007-7 stay the same across resets of the
  intake database (R-093), and across a change to `doc-intake`'s data file
  for every entry whose key stays (C-008, C008-9a). A consumer may keep them, but should look them up
  again after an `odoo_unreachable` that lasted across a reset.

- **C007-21 No answer at all.** When the cluster or the tunnel cannot be
  reached, the client gets a network error, not a refusal. The outcome is
  unknown. A retry with the same `idempotency_key` settles it (C007-15).
- **C007-22 A ceiling per reset period.** At most 300 bills are created
  through this contract in one reset period of the intake database. The next
  request is refused with `period_limit` until the next reset. Nothing on
  this path calls a model, so D-047's limits do not bound it, and the disk
  is not bounded by its declared size (C-008, C008-13). Beyond this,
  idempotency (C007-15) and the 50 lines of a bill apply (R-097).
- **C007-23 Every call is logged.** Each tool call, refusals included, gets
  an audit entry with its code, under the actor kind "named consumer"
  (R-050, R-051).

### Testing against it

- **C007-20** `odoo-copilot` provides a fake server for `doc-intake`'s build
  and CI (R-089). It needs no Odoo, no key and no network beyond the local
  machine. It answers every tool with the examples below, gives each refusal
  code for a documented input, and keeps keys for C007-15 in memory. Its
  location and how it is started are **pending** `odoo-copilot`'s design.

## Examples

A lookup, then a bill, then the retry of the same request.

```json
{"tool": "lookup_vendors", "arguments": {"vat": "XX123456789"}}
{"ok": true, "vendors": [{"id": 7, "name": "Example Supplies Ltd", "vat": "XX123456789"}]}
```

```json
{"tool": "create_draft_vendor_bill", "arguments": {
  "idempotency_key": "rev-000184",
  "acceptance": {"role": "demo_visitor", "review_item": "rev-000184", "accepted_at": "2026-12-09T14:02:11Z"},
  "source_document": "doc-invoice-0012",
  "vendor_id": 7, "bill_reference": "INV-5531", "bill_date": "2026-11-28",
  "currency": "EUR",
  "lines": [{"description": "Paper cups, 1,000", "quantity": "2", "unit_price": "40.00", "tax_ids": [3]}],
  "stated_totals": {"untaxed": "80.00", "tax": "16.00", "total": "96.00"}}}
```

A refusal:

```json
{"ok": false, "code": "vendor_unknown", "message": "No vendor with id 99 in this database."}
```

The names, VAT numbers and amounts above are invented.

## Versioning

- **While Proposed,** the version is `0.x` and may change by agreement
  between `odoo-copilot` and `doc-intake`.
- **On becoming Active,** it is `1.0`.
- **After that:**
  - an added optional argument, result field, tool or refusal code keeps
    the major version;
  - a removed or renamed one, or a changed meaning, is a new major version.

  Either is agreed by both projects.

## Pending questions

- (a) Settled: the backend's public address is `copilot.bok1c4.com`
  (C007-1).
- (b) The fake's location and start command (C007-20).
- (c) Which currencies. `doc-intake` expects two, and the contract carries
  any number. The seed holds what its data file lists (R-092; C-008,
  C008-9a).
- (e) Settled: the ceiling of C007-22 is R-097, by amendment S-5, approved
  by the owner on 2026-12-09.
- (d) Settled: `odoo_unreachable` and `invalid_request` are in R-091 by
  amendment S-1, approved by the owner on 2026-12-09.

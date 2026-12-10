# Design: doc-intake

- Status: Approved 2026-12-10
- Spec: approved 2026-12-09
- Last updated: 2026-12-10

Written by the `doc-intake` project session on 2026-12-10, after the owner's
"We want to start with stage 2 and to continue working on our projects. Lets
go", relayed by the coordinating session. It says how the approved SPEC.md
is met. No code is written before the owner approves it (root rule 3), and
building starts only when D-022 allows it.

Approved by the owner on 2026-12-10, in the `doc-intake` session's chat:
"Approve the design". The question put was whether the owner approves the
design at head `6288b8f` of workspace pull request 369. The approval
covers this document and ADR-0001 to ADR-0003, as revised after the
coordinating session's review, with the six choices the owner confirmed
("Yes, all six"). The change to R-061 still needs amendment S-1, approved
by the owner, before the part of the design that rests on it is built. It
does not give the other projects' approvals listed under "Dependencies not
yet approved", and building starts only when D-022 allows it.

It also uses facts learned after the spec was approved: a full invoice page
is read as an image at 16 to 17 units (OQ-011, OQ-025), an invented VAT
number must take a real country's form (OQ-026), and the eval set's place
when descriptions are split per service (C-005, S-27). Where the spec's text
is out of date on these, "Open questions" says so.

Points marked **Confirmed by the owner** were choices this design made that
the spec leaves open. They were put to the owner in the `doc-intake`
session's chat on 2026-12-10, listed one by one, and the owner answered
"Yes, all six". That is not the approval of this design. "Choices the owner
confirmed" at the end lists them.

## Summary

doc-intake is two deployable pieces and a set of files:

| Piece | Where it runs | Language |
| --- | --- | --- |
| **Backend:** reads a document, issues review items, looks up references and creates drafts through C-007 | Railway, sleeping when idle | Python |
| **Review app:** the queue a visitor works in, as static pages | Vercel | TypeScript, Next.js |

The files, all in this folder: the records and the documents rendered from
them, the seed file, the eval set and its disclosures.

Four choices carry the design:

1. **Every page is read as an image** (ADR-0001, OQ-019). One model call
   reads a whole invoice, PDF or scan, and returns the fields as JSON. A
   PDF's text layer is not used in the first version; it is the first
   thing to try if PDFs read worse than they should.
2. **The visitor's browser holds the review** (ADR-0002, OQ-023). The
   backend keeps nothing between requests. A review item's id is signed by
   the backend, so it proves by itself which read it came from, for which
   document and when (R-029, R-043, R-060).
3. **The fixed set is generated, then committed** (ADR-0003). Records in
   YAML are rendered to PDFs and scans by a generator that gives the same
   bytes every time. The documents are files in the repository, so the
   review app, the backend and the eval set all read the same ones.
4. **Code decides everything a model need not.** The model only reads.
   Normalising values, computing totals, raising `totals_inconsistent`,
   matching references, refusing ids and calling C-007 are plain code,
   tested without a model.

## Components

```mermaid
flowchart LR
  subgraph Browser
    APP[Review app<br/>static pages, local storage]
  end
  subgraph Railway
    HTTP[http]
    ITEMS[items<br/>signed ids]
    READ[reader]
    NORM[normalise and checks]
    REFS[refs]
    C7[c007 client]
    DOCS[documents<br/>fixed set]
  end
  subgraph platform
    LIB[portfolio_platform<br/>models, telemetry]
  end
  subgraph Cluster
    MCP[odoo-copilot MCP server<br/>C-007]
  end
  APP -- HTTPS, CORS --> HTTP
  HTTP --> ITEMS
  HTTP --> READ
  READ --> DOCS
  READ --> LIB
  READ --> NORM
  HTTP --> REFS
  REFS --> C7
  HTTP --> C7
  C7 -- tunnel --> MCP
```

The backend is one package, `doc_intake`, with these modules:

| Module | Does | Requirements |
| --- | --- | --- |
| `documents` | The fixed set's manifest: each document's id, form, layout, page images and record. Refuses any other id | R-001 |
| `reader` | One read: opens a question with platform's library, sends the page images, parses the JSON answer, returns an extraction or an outcome | R-010, R-011, R-015 to R-018, R-055, R-065 |
| `normalise` | Turns read text into typed values: dates, decimals, tax rates, currency codes. The glossary's "equal" | R-012, R-013, R-054 |
| `checks` | Computed totals with tax per line, `totals_inconsistent`, the form checks of C-007 | R-014, R-023 |
| `items` | Issues a review item id only with an extraction, never with another outcome, and verifies ids: an HMAC-SHA256 over the version, document, time and random part, compared in constant time | R-029, R-043 |
| `refs` | Vendor, tax and currency lookups through C-007, and the reference problems | R-030 to R-032 |
| `c007` | The MCP client for C-007's five tools, and the outcomes of a call | R-034 to R-042 |
| `http` | The routes, CORS, the visitor's address, the time limits | R-001, R-016, R-055, R-063 |
| `telemetry` | Traces, logs and the metrics of R-073, through platform's library | R-062, R-072, R-073 |
| `evals` | The eval entry point | R-050 to R-054 |

Outside the package, in this folder:

| Path | Holds |
| --- | --- |
| `data/records/` | One YAML record per document, the ground truth |
| `data/vendors.yaml` | The invented vendors with their VAT numbers |
| `data/odoo-seed.yaml` | The seed file of C008-9a, written from `vendors.yaml` and the tax rates |
| `documents/` | The rendered fixed set: `<id>.pdf` for a PDF, and `<id>-p1.png` (or `.jpg` for a scan) for each page |
| `generator/` | The script that renders `documents/` from `data/`. Used in development only, never deployed |
| `evals/eval-set.yaml`, `evals/DISCLOSURES.md` | The eval set and C-016's file |
| `app/` | The review app |

### The review app

Static pages built by Next.js as an export, with no server of its own:

- **The list** of the fixed set, with each document's state for this
  browser (R-028).
- **The review screen**: the page images on one side, the fields and lines
  on the other (R-020), with flags and reference problems at their field
  (R-021), editing (R-022), and one accept button (R-024).
- **The notice** of R-067, above the fields, shown before any field can be
  edited.

It talks only to the backend, by `fetch`, over HTTPS. The backend's CORS
allows exactly one origin, the review app's. Its page images are
copied from `documents/` when it is built, so it serves them itself.

### Where a review lives

In the browser's local storage, one entry per review item, holding the
signed id, the extraction and the corrections (R-061). The entry is
removed:

- when the item is rejected;
- when a draft is created, or a refusal is final (R-038's first four
  cases);
- when the item is 24 hours old, at the next visit to any page of the app.

What stays for the list is the document's state and, for a created draft,
the bill's id and the next reset's time. No value of the item stays.

**A change to R-061,** agreed by the owner on 2026-12-10 ("Yes, all
six") and to be made by amendment S-1: an item whose outcome is not known
(R-039) keeps its values until it is settled or 24 hours have passed,
since sending again needs the same values. R-061's second criterion says
an accepted item's values are gone, so this is a change of behaviour, not
a reading. It goes into the spec amendment this design plans ("Open
questions"). The owner agreed to the change; the amendment's text is still
to be approved, and until it is, the design holds only for it.

## Main flows

### A read (step 1 and later)

```mermaid
sequenceDiagram
  participant V as Visitor (review app)
  participant B as Backend http
  participant R as reader
  participant L as platform library
  participant M as Image model
  V->>B: POST /reads {document}
  B->>B: document in the fixed set? (R-001)
  B->>R: read(document, visitor address)
  R->>L: question(address)
  L-->>R: Question, or LimitReached
  R->>L: generate(page images as data addresses, JSON schema)
  L->>M: one request with an image
  M-->>L: JSON text
  L-->>R: Answer, calls
  R->>R: parse, normalise, flags, computed totals
  R-->>B: extraction, or an outcome
  B->>B: with an extraction only, issue a signed review item id
  B-->>V: {outcome, item, extraction}
  V->>V: store the item locally
```

- **One call reads the invoice.** All page images go in one message, as
  `data:` addresses, because a public address is refused (OQ-011). Every
  document of the fixed set has one page; the reader takes up to two.
- **The answer is asked for as JSON** with `response_format` of type
  `json_schema` (C009-5): each header field and each line field as
  `{"text": str | null, "state": "read" | "unreadable" | "missing"}`. The
  model returns text as printed; `normalise` turns it into values.
- **A malformed answer** is asked for once more, if at least 60 seconds of
  the read's 120 remain (R-055). That is at most two counted calls of the
  six a question allows (R-017). A second malformed answer is
  `read_failed` (R-015).
- **Outcomes** come from C-009's closed set: `LimitReached` becomes
  `limit_reached`, `NoCapacity` becomes `no_capacity`, anything else
  `read_failed` (R-016).
- **The visitor's address** is the `X-Real-Ip` header Railway sets
  (platform OQ-063). It goes to `question()` and nowhere else (R-063).

### Accepting before step 3

The review app checks the form of every value (R-023), shows the accept
button, and on acceptance marks the item accepted with the sentence of
R-027. Nothing is sent. The item's values are then removed (R-061).

### Accepting with drafts (step 3)

```mermaid
sequenceDiagram
  participant V as Visitor (review app)
  participant B as Backend http
  participant C as c007 client
  participant S as MCP server (C-007)
  V->>B: GET /intake-status
  B->>C: intake_status
  C->>S: tools/call intake_status
  S-->>B: reachable, next reset
  B-->>V: online or offline, next reset
  V->>B: POST /lookups {item, vendor, rates, currency}
  B->>B: verify item id (R-043)
  B->>C: lookup_vendors, lookup_purchase_taxes, lookup_currencies
  C->>S: three calls
  B-->>V: ids, reference problems
  V->>V: visitor corrects, accepts (one step)
  V->>B: POST /drafts {item, accepted values}
  B->>B: verify item id and document, form checks
  B->>C: create_draft_vendor_bill(key = item id)
  C->>S: tools/call
  S-->>B: bill, or refusal, or no answer in 35 s
  B-->>V: created / refused(code) / unknown
  V->>V: settle or keep the item (R-039)
```

- **Lookups** need a valid item id, so nothing on this path can be called
  without a read behind it (R-043). The backend asks C-007 for the whole
  list of vendors, taxes and currencies and keeps the three lists in its
  process for 5 minutes. C-007 gives whole lists: `lookup_vendors` with
  neither argument returns all vendors (C007-5), and the other two take no
  argument and list all (C007-6, C007-7). C-007 states no size limit. The
  intake database holds this project's 8 vendors and Odoo's sample data
  (C008-5, C008-9), so tens of entries, not thousands. They are the seed's data, not a visitor's. Every
  match is made on those lists, so however often a lookup is asked, C-007
  sees at most three calls per process every 5 minutes.
- **Vendor matching** (R-030): by `vendor_vat` when the extraction has one,
  with spaces removed and letters upper-cased, matched exactly; otherwise
  by the whole name ignoring case, as C-007's `name` argument would
  (C007-5). More than one
  vendor is `vendor_ambiguous`, none is `vendor_not_found`.
- **Tax matching** (R-032): a line's rate equal to one purchase tax's
  `rate`, as decimals. A rate of 0 with no such tax is sent with no tax.
- **The acceptance** sends the values shown, with the vendor's and taxes'
  ids from the lookups, `idempotency_key` and `acceptance.review_item`
  both set to the item id, the role `demo_visitor`, and `accepted_at`
  taken from the backend's clock when the acceptance arrives (R-035). The
  item's 24 hours are checked against the same clock, so a visitor whose
  own clock is wrong is not refused. A resend gets a new `accepted_at`,
  which C-007 leaves out of "same content" (C007-15).
- **Time limits:** the backend waits 35 seconds for C-007 (C007-17 answers
  within 30); the app waits 40 seconds for the backend. A wait that ends
  is "not known" (R-039).
- **Sending again** (R-039) sends the same stored request. C-007 answers
  with the first result if the bill exists (C007-15).
- **Status** is asked when a review item is opened and before acceptance.
  No answer within 5 seconds is "offline" (R-041).

## How each requirement is met

| Requirement | How | Where |
| --- | --- | --- |
| R-001 | Only ids of the manifest are read; no route takes a file | `documents`, `http` |
| R-002 | Each document is rendered from one record by the generator; a test renders again and compares bytes | `generator/`, tests |
| R-003 | Three layouts, each rendered as a PDF with a text layer, a scan and a degraded scan | `generator/` |
| R-004 | A record's `planted` field names its problem; the generator applies it | `data/records/`, `generator/` |
| R-005 | Names from `data/names.yaml`; VAT numbers from the generator (see "Data") | `data/`, `generator/` |
| R-006 | `odoo-seed.yaml` written from `vendors.yaml`; a test checks every unplanted record against it, and that no `key` changed meaning against the last commit | `data/`, tests |
| R-010, R-011 | The JSON schema asks for every field; the extraction carries the document id | `reader` |
| R-012, R-013 | The model's `state` per field; `normalise` turns an unparsable value into `unreadable` | `reader`, `normalise` |
| R-014 | Computed totals with tax rounded per line; flag when not equal | `checks` |
| R-015, R-016 | Parse once, ask once more, then `read_failed`; C-009's outcomes mapped | `reader` |
| R-017, R-018 | One `question()` per read; no other route touches the library | `reader`, `http` |
| R-020 to R-022 | The review screen | `app/` |
| R-023 | The same form checks in the app and the backend: C-007's lengths, places and line count | `app/`, `checks` |
| R-024, R-025 | One button; the item's values are frozen once accepted and sent as shown | `app/` |
| R-026 | Only acceptance sends a request | `app/` |
| R-027 | A build setting says whether drafts are on; off, acceptance sends nothing and says so | `app/` |
| R-028 | The list reads local storage | `app/` |
| R-029, R-043 | Signed ids with the read's time and document (ADR-0002) | `items` |
| R-030 to R-033 | Lookups and reference problems; totals mismatch does not block | `refs`, `app/` |
| R-034 to R-036 | The create call and the result shown | `c007`, `app/` |
| R-037 | The only outgoing address to the cluster is C-007's; a test lists the client's calls | `c007`, tests |
| R-038 to R-040 | Each code mapped; no timer; resend only on the visitor's click | `c007`, `app/` |
| R-041, R-042 | `intake_status` relayed | `c007`, `http`, `app/` |
| R-050 to R-054 | The eval set and its entry point (see "Test strategy") | `evals/`, `doc_intake.evals` |
| R-055 | A 120-second deadline on a read; the app shows that it is reading | `http`, `app/` |
| R-056 | `memory_budget_mb: 192`; the peak memory metric (C002-17) | `platform.yaml`, `telemetry` |
| R-057 | A test reads the descriptions: Railway and Vercel only, no database, no volume | tests |
| R-060, R-061 | No store on the backend; local storage in the app (ADR-0002). R-061 as amended (see "Where a review lives") | `http`, `app/` |
| R-062 | Logs and spans carry ids, codes, counts and durations; a test searches all output | `telemetry`, tests |
| R-063 | The address read in one place and passed only to `question()` | `http`, tests |
| R-064 | Keys read from the environment only; CI and evals use the fake and test values | tests |
| R-065 | The library only; no model named in production | `reader`, tests |
| R-066 | The eval set names only fixed-set documents | tests |
| R-067 | The notice, shown before any field can be edited | `app/` |
| R-070 | The descriptions (see "Deployment") | `platform.yaml` files |
| R-071 | The gate (C-001, D-033) | platform's workflow |
| R-072, R-073 | Traces through platform's telemetry helper; counters and histograms | `telemetry` |
| R-074 | Waits for C-012 (OQ-024) | none yet |
| R-075 | `evals/DISCLOSURES.md` | `evals/` |
| R-076 | The site's link (D-075) | `site` |
| R-077 | An ADR for every way of reading tried | `docs/adr/` |

## Interfaces to other projects

| Contract | Role | How it is used |
| --- | --- | --- |
| C-001 | Consumer | One `doc-intake/platform.yaml` with `target: none` in step 1. From step 2, one description per part (platform ADR-0011, not yet built): `backend/platform.yaml` (Railway) and `app/platform.yaml` (Vercel) |
| C-002 | Consumer | Through `portfolio_platform.telemetry`, as `ask-boris` does |
| C-005 | Consumer | `evals/eval-set.yaml` at `doc-intake/evals/`, package and `requirements.lock` beside SPEC.md (S-27). Needs P-004 for the output kind `extraction` |
| C-007 | Consumer | Version 0.3, Active; version 1.0 has the same text (odoo-copilot PR 358). The MCP client of the official `mcp` Python SDK, Streamable HTTP, one stand-alone session per call (C007-1). Built against `odoo-copilot`'s fake, whose place is pending (C-007 (b)) |
| C-008 | Supplies its seed file | `data/odoo-seed.yaml` (C008-9a) |
| C-009 | Consumer | `question()` and `Question.generate()`, with images as `data:` addresses and `response_format` |
| C-010 | Through `evals` | R-052's figures per field need P-004 |
| C-016 | Provider | `evals/DISCLOSURES.md` |

## Data

All of it is invented (root rule 6).

### Records

One YAML file per document:

```yaml
id: inv-007
layout: b            # a, b or c
form: degraded_scan  # pdf, scan or degraded_scan
vendor: ven-nl-02    # a key of vendors.yaml
bill_reference: "INV-2026-0417"
bill_date: 2026-11-28
due_date: 2026-12-28 # may be absent
currency: EUR
lines:
  - {description: "Paper cups, 1,000", quantity: "2", unit_price: "40.00", tax_rate: "21"}
stated_totals: {untaxed: "80.00", tax: "16.80", total: "96.80"}
planted: null        # or {kind: unreadable, field: bill_date}, and so on
```

Stated totals are computed by the generator with tax per line, unless
`planted` is `totals_inconsistent`, which changes one stated total by a
named amount.

### The fixed set

**Confirmed by the owner** on 2026-12-10 ("Yes, all six"): 18 documents.

| Documents | What | Used by |
| --- | --- | --- |
| 9 | No planted problem: each of the 3 layouts as a PDF, a scan and a degraded scan | R-050 eval cases |
| 3 | One planted flag each: `unreadable`, `missing`, `totals_inconsistent` | R-051 eval cases |
| 4 | One planted reference problem each: `vendor_not_found`, `vendor_ambiguous`, `tax_not_found`, `currency_not_active` | Tests and the demo |
| 2 | A document with no due date and a vendor with no VAT number printed; a document with a 0 % line | Tests and the demo |

Every document is one A4 page at 150 dpi, the size `platform` checked.

### Vendors, taxes and currencies

**Confirmed by the owner** on 2026-12-10 ("Yes, all six"):

- **8 vendors**, 4 in the Netherlands and 4 in Belgium, two of which share a
  name and differ in VAT number (for `vendor_ambiguous`).
- **Purchase taxes** at 21, 9 and 6 percent, not included in price. A
  planted `tax_not_found` uses 13 percent.
- **Currencies** EUR and USD active. A planted `currency_not_active` uses
  GBP.

### VAT numbers

Odoo 20.0 refuses a prefix that no country uses when the vendor has a
country, and C008-9a always gives one (OQ-026). So each number has its
country's real form and a valid checksum, made by the generator from a
plain ascending run of digits, as `odoo-copilot` did (`NL123456782B01`,
`BE0123456749`). A test checks the form and the checksum with
`python-stdnum`.

That a number belongs to no real company cannot be proven offline.
**Confirmed by the owner** on 2026-12-10 ("Yes, all six"): the owner checks the eight numbers once, by hand, on the EU's
public VIES page. For each number, `data/vendors.yaml` records the result
in the owner's words, with where and when the owner gave it (this
session's chat and the date). A number VIES reports as valid is replaced.

### Documents in the repository

About 18 page images of 90 to 120 KB and 9 PDFs: under 3 MB together.
The generator uses fixed seeds for noise and skew and writes PDFs without
dates or random ids, so a second run gives the same bytes (R-002).

## Test strategy

- **Unit tests,** with no network:
  - `reader` against platform's model fakes, with scripted answers: a good
    answer, malformed answers, each outcome of C-009, a slow answer for the
    deadline;
  - `normalise` and `checks` against tables of printed values, including
    `0.20` and `20` for one tax rate (platform's check saw both);
  - `items`: a true id, a changed character, another document, an id one
    minute past 24 hours, all after a fresh process; and no id for a read
    that ended `limit_reached`, `no_capacity` or `read_failed` (R-029,
    R-043);
  - `refs` and `c007` against an in-process fake of C-007 built from its
    examples until `odoo-copilot`'s fake exists;
  - the app's logic in TypeScript tests: form checks, local storage, the
    states of the list.
- **Generator tests:** bytes repeat; every record's values are printed on
  its document (by the PDF's text layer for PDFs); the seed file covers
  every unplanted record; keys keep their meaning.
- **Privacy tests** (R-062 to R-064): a read, a correction, an acceptance
  and a refusal run with every exporter captured in memory; the output is
  searched for every value of the record, for the address used and for
  every key's test value.
- **Contract tests:** C-007's examples against `odoo-copilot`'s fake, once
  it exists (C007-20), with no key and no network.
- **End to end,** once, at step 3: one acceptance against the demo on the
  cluster, by hand, recorded (R-034, R-037).
- **Eval:** the 12 cases of SPEC.md's eval plan, through the harness on
  `main`.

Each test names its requirement (`test_r043_changed_id_is_refused`).

### The eval set

- **Entry point:** `doc_intake.evals:extract`, input `{document: <id>}`.
  It runs a read in development mode (no visitor) and returns the
  extraction with `calls`, in the shape `evals`' draft S-28 proposes for
  the kind `extraction`: every value a string, dates as `YYYY-MM-DD`,
  amounts and rates as decimals (`"21"`, never `"0.21"`), an unread value
  as null, and a line field's flag named `lines.<n>.<name>` from 1. The
  library's refusals pass through and end the run (C005-13, C005-14); a
  `read_failed` raises an error, which fails that case only.
- **Cases:** the 9 and the 3 of the eval plan. Each case's `expected` holds
  the record's values (R-050) or its planted flag (R-051), written from the
  records by a script; a test checks the eval set against the records.
- **Not yet runnable.** C-005 has no output kind for an extraction and no
  check that compares fields or looks for a flag (P-004, OQ-021). Until
  `evals` adds them, the eval set is written and dry-run checked. No check
  of our own stands in for theirs (C005-7). Tests on fakes do not measure
  how well a page is read, so **step 1 is not finished until the eval set
  has run** on `main` and its result is published.
- **Cost:** about 17 units a page (OQ-025), so 12 cases use about 200 units
  and at most about 410 if every answer needs a second call, within 1,000
  (R-053).

## Deployment and operations

### Step 1

`doc-intake/platform.yaml` with `target: none`, a `tests` command, and,
once P-004 is in C-005, the `evals` command
(`sh ../evals/bin/run-evals.sh evals/eval-set.yaml`). Nothing is deployed.
Step 1 ends with the first published eval result, not with the tests.

### Step 2

Two parts, once `platform` builds ADR-0011 and a Vercel deploy:

| Part | Description | Settings |
| --- | --- | --- |
| `backend/` | `backend/platform.yaml`, `target: railway` | `memory_budget_mb: 192`; sleeps; no volume, no database; image built from `doc-intake/` and platform's library (`build_paths`); the `evals` command moves here |
| `app/` | `app/platform.yaml`, `target: vercel` | A static export; the backend's address and whether drafts are on are build settings, not keys |

The package, `pyproject.toml`, `requirements.lock` and the eval set stay
at `doc-intake/` (S-27).

### Keys of the backend

Named under `keys`, values made by the owner (C-001, platform's key
record):

| Key | For |
| --- | --- |
| `CLOUDFLARE_GATEWAY_TOKEN`, `COUNT_STORE_SECRET` | Platform's library (C-009) |
| `OTEL_EXPORTER_OTLP_HEADERS` | Telemetry (C-002) |
| `DOC_INTAKE_ITEM_KEY` | Signing review item ids (R-043) |
| `DOC_INTAKE_C007_KEY` | C-007's bearer key, from step 3 |

### Step 3

Drafts are switched on by the app's build setting, once C-007's address
answers and the Odoo demo holds this project's database (C-008).

### Operations

- **Cold start:** the backend sleeps (D-041). The first read after a sleep
  waits for it to wake; the app says "reading" from the first moment
  (R-055).
- **Metrics** (R-073): `doc_intake.reads` by outcome,
  `doc_intake.read.duration`, `doc_intake.items` by accepted or rejected,
  `doc_intake.corrections` by field name, `doc_intake.drafts` by result or
  code, and C-002's peak memory. No value is an attribute.
- **When the cluster is off,** reading and reviewing work, and the step
  into Odoo shows offline (R-041).

## Risks

| Risk | What it would do | What is done |
| --- | --- | --- |
| The image model reads PDFs worse than their text layer would | R-050 fails on PDFs | ADR-0001 names the text-layer variant as the first thing to try, measured by the same cases (R-077) |
| The image model's quota refusal is not told apart from a fault (C009-6) | `no_capacity` shown as `read_failed` | Both tell the visitor to try later; the wording is the same |
| A visitor's browser clears its storage | The review is lost | Told in the notice (R-067); the document can be read again |
| An id's secret leaks | Ids could be forged | It is rotated; old ids fail; drafts are still bounded by C-007's 300 a period |
| Image calls cost more than measured | Fewer eval cases fit | The first run measures (OQ-025); cases go down, never checks |
| One valid id asks for lookups many times in its 24 hours | Load on C-007 and the tunnel | The lists are kept 5 minutes per process, so C-007 gets at most three calls per process in that time, whatever is asked. Drafts are bounded by idempotency and C-007's 300 a period |
| Railway's 512 MB is nearly full (480 with ours) | No room for the next service | 192 MB is measured and lowered if the peak allows |
| P-004 is not agreed | No published accuracy | Step 1 is measured by tests until then; the spec's G-4 waits |

## Task breakdown

Ordered by the brief's order of delivery. Each task is written test first
and names its requirements.

**Step 1: measured in development**

| Task | What | Requirements |
| --- | --- | --- |
| T-01 | Package skeleton, `pyproject.toml`, `platform.yaml` (`target: none`), the tests command | R-057, R-065 |
| T-02 | Names, vendors with VAT numbers, the seed file, and their tests | R-005, R-006 |
| T-03 | Records and the generator: three layouts, PDFs, scans, degraded scans, planted problems; the committed fixed set | R-002 to R-004 |
| T-04 | `documents` and `reader`, against platform's fakes | R-001, R-010, R-011, R-015 to R-018 |
| T-05 | `normalise` and `checks` | R-012 to R-014, R-023, R-054 |
| T-06 | The eval set, its entry point, `DISCLOSURES.md`; a dry run. Runs when P-004 is in C-005 | R-050 to R-053, R-066, R-075 |

**Step 2: the review queue live**

| Task | What | Requirements |
| --- | --- | --- |
| T-07 | `items` | R-029, R-043, R-060 |
| T-08 | `http` and `telemetry`, with the privacy tests | R-055, R-062 to R-064, R-072, R-073 |
| T-09 | The review app without drafts | R-020 to R-028, R-061, R-067 |
| T-10 | The two descriptions and the deploys, when ADR-0011 and the Vercel deploy exist | R-056, R-070, R-071 |

**Step 3: drafts in Odoo**

| Task | What | Requirements |
| --- | --- | --- |
| T-11 | `c007` client and `refs`, against the fake | R-030 to R-033, R-037 |
| T-12 | Drafts in the backend and the app: create, results, refusals, resend, status, next reset | R-034 to R-036, R-038 to R-042 |
| T-13 | One acceptance end to end against the demo, recorded | R-034, R-037 |

Throughout: R-074 waits for C-012, R-076 for the site's slice for demos,
and R-077 is an ADR for each way of reading tried.

## Dependencies not yet approved

| What | Whose | Needed by |
| --- | --- | --- |
| P-004: an `extraction` output kind and two checks in C-005, figures per field in C-010 | `evals`, the owner | T-06 running |
| ADR-0011's build: one description per part, and a Vercel deploy | `platform`, every C-001 consumer | T-10 |
| C-007's fake and its start command (C-007 (b)) | `odoo-copilot` | T-11, contract tests |
| C-008 Active, and the demo with this project's database | `odoo-copilot`, `platform` | T-13 |
| C-012, or another way to publish operating numbers | `platform`, `site` | R-074 |
| A JSON-schema answer from the image model with an image in the request: not yet seen; `platform`'s check of 2026-12-09 printed free text. If the model ignores the schema, every read ends `read_failed`. `platform` proposes one more development call to check it (2026-12-10). Without `response_format`, asking for JSON in the prompt returned JSON inside a fenced block (platform OQ-094). If the schema is ignored, the reader asks in the prompt and parses the fenced block, and T-04 measures that | `platform` | T-04 |
| D-068: one daily share and a visitor's 10 questions are shared by every demo, accepted only while `ask-boris` is the only one. Step 2 is the second demo, and ten reads would use up a visitor's questions on `ask-boris` too. Decided again by the owner before step 2 goes live | The owner, through the coordinating session | T-10 |
| The public addresses and DNS (see "Choices for the owner") | The owner | T-10 |

Steps 1 and 2 need nothing from the cluster.

## Open questions

See ../OPEN_QUESTIONS.md. This design takes up OQ-019 (ADR-0001) and the
contents of OQ-020 ("Data").

**SPEC.md to change** by an amendment, S-1, which the owner approves, with
the note that it reads C-007 version 1.0 once `odoo-copilot`'s PR 358 is
merged. One changes behaviour:

- R-061: an item whose draft outcome is not known keeps its values in the
  browser until it is settled or 24 hours have passed (see "Where a
  review lives").

The others correct text and change no requirement:

- R-005's "Needs" line describes a VAT form Odoo refuses (OQ-026);
- "What this spec rests on" and "Production allowance" predate `platform`'s
  check of a full page (OQ-011);
- "What one run costs" estimates 540 to 1,080 units; measured, about 200
  (OQ-025).

### Choices the owner confirmed

Put to the owner in the `doc-intake` session's chat on 2026-12-10 and
confirmed with "Yes, all six":

- **OQ-019, how a document is read:** every page as an image, one call
  (ADR-0001).
- **The fixed set:** 18 documents, as in "Data".
- **Vendors, taxes and currencies:** 8 vendors in NL and BE; 21, 9 and 6
  percent; EUR and USD.
- **VAT numbers:** checked once by hand on VIES by the owner.
- **R-061 changed** as above, by amendment S-1.
- **Addresses:** the review app at `doc-intake.bok1c4.com`, through
  Vercel, and the backend at the address Railway gives it, with no DNS
  of its own. The backend's CORS allows the app's origin only. The DNS
  record is the owner's to make.

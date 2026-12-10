# Changelog: doc-intake

Newest first. Format is described in ../shared/CONVENTIONS.md.

## 2026-12-10, T-04

- Added: design task T-04 (R-001, R-010, R-011, R-015 to R-018, R-055,
  R-065), on the owner's "Start T-04": `doc_intake.documents` (the fixed
  set from its manifest, page images as `data:` addresses, any other id
  refused) and `doc_intake.reader` (one question per read, the page images
  to the image model with a JSON schema, at most two counted calls, the
  four outcomes, the two-minute deadline, refusals passed on for an eval
  run). Tested against platform's fakes of the gateway and the count
  store; no model is called.

## 2026-12-10, T-03

- Added: design task T-03 (R-002 to R-006), on the owner's "Start T-03":
  18 records in `data/records/`, the generator that renders them
  (`generator/records.py`, `generator/render.py`), and the rendered fixed
  set in `documents/` with its manifest, 2.3 MB. Three layouts; 7 PDFs
  with a text layer and a page image, 11 scans, of which 4 degraded; every
  flag and reference problem planted once. Pillow 13.0.0, pypdfium2 5.15.2
  and ReportLab 5.1.3 added to the test lock: the generator is
  development code, and a test renders the set again and compares bytes.

## 2026-12-10, T-02

- Added: design task T-02 (R-005, R-006), on the owner's "Start T-02":
  `data/names.yaml` (invented company names), `data/vendors.yaml` (8
  vendors, 4 in the Netherlands and 4 in Belgium, two sharing a name, VAT
  numbers in each country's form with valid checksums, VIES checks
  pending), `data/seed-keys.yaml` (what each key has named),
  `data/odoo-seed.yaml` (C008-9a; taxes at 21, 9 and 6 percent; EUR and
  USD), and `generator/` that makes the numbers and writes the seed file.
  `python-stdnum` 2.2 added to the test lock to check the numbers
  independently. Keys use `_`, not `-`: `odoo-copilot`'s reader of the file
  takes only lower-case letters, digits and `_`.

## 2026-12-10

- Added: design task T-01 (R-057, R-065), on the owner's "Start T-01": the
  `doc_intake` package, `pyproject.toml`, `requirements-test.lock`,
  `scripts/test.sh` and `platform.yaml` with `target: none`. Tests: the
  package installs and imports; the description runs this folder's tests,
  deploys nothing and asks for nothing that costs money; the package
  depends only on platform's library; no model is called except through
  it, and none is named.
- Added: `docs/spec-amendments.md` with S-1, proposed for the owner: R-061
  keeps the values of an item whose draft outcome is not known until it is
  settled or 24 hours pass; C-007 read at version 1.0, the same text;
  R-005's "Needs" line, "What this spec rests on", "Production allowance"
  and "What one run costs" brought up to date. SPEC.md is changed only
  after the owner approves.
- Decided: `docs/design.md` approved by the owner in the `doc-intake`
  session's chat ("Approve the design"), at head `6288b8f` of workspace
  pull request 369. ADR-0001 to ADR-0003 accepted with it.
- Decided: the draft design's six choices, confirmed by the owner in the
  `doc-intake` session's chat ("Yes, all six"): OQ-019 resolved (ADR-0001);
  the fixed set, vendors, taxes and currencies; the VIES check by hand; the
  change to R-061, to be made by amendment S-1; the addresses. Not the
  approval of the design.
- Added: `docs/design.md`, a draft for the owner, with ADR-0001 (every page
  read as an image, in one call), ADR-0002 (the browser holds the review,
  and the id proves itself) and ADR-0003 (the fixed set generated, then
  committed).

## 2026-12-09

- Changed: `platform`'s check recorded under OQ-011 and OQ-025: a full
  A4 invoice page, clean and degraded, is read as a `data:` address at 16
  to 17 units, and refused as an `https` address. SPEC.md is not changed;
  its "What this spec rests on" and "What one run costs" are out of date
  until the next amendment.
- Changed: OQ-026 resolved by `odoo-copilot`'s test on Odoo 20.0: an
  invented VAT number takes a real country's form with a valid checksum,
  since a prefix no country uses is refused. SPEC.md is not changed; its
  R-005 "Needs" line is out of date until the next amendment.
- Decided: SPEC.md approved by the owner in the `doc-intake` session's
  chat ("Approve the spec"), at head `d6e9fd2` of workspace pull request
  347, with image input for a full page stated as unconfirmed.
- Decided: the five choices of the draft spec, confirmed by the owner in
  the `doc-intake` session's chat ("Yes, all five"): OQ-018, OQ-022 and
  OQ-023 resolved; OQ-024's memory budget answered; a read's 120 seconds.
  P-005 and P-006 withdrawn. Not the approval of the spec.
- Changed: the draft spec after the coordinating session's review. A
  review item's id must prove itself with nothing stored (R-029, R-043,
  with a secret of the backend); R-067 added, the visitor is told what is
  kept before typing; what the spec rests on for image input, and what
  follows if it fails, is stated; R-005's VAT form waits for `odoo-copilot`
  (OQ-026); the shared daily allowance and what the R-051 gate lets through
  are stated; R-055 and R-061 made exact.
- Changed: SPEC.md rewritten as a draft for the owner, in the form of
  ../shared/CONVENTIONS.md: 63 requirements, each with one behaviour, a
  "Why" and given/when/then acceptance, an eval plan with a thresholds
  table, and the interfaces checked against C-007 and C-008 version 0.3. It
  replaces the first draft below and renumbers it, which was never approved:
  R-001 became R-001 to R-005; R-002, R-010 to R-015; R-003, R-016 to R-018
  and R-065; R-004, R-020 to R-026; R-005, R-030 to R-033; R-006, R-034 to
  R-037; R-007, R-038 to R-040; R-008, R-027, R-041 and R-042; R-009, R-006;
  R-010, R-050 to R-054; R-011, R-055 to R-057 and R-070 to R-077; R-012,
  R-029 and R-060 to R-066. R-043 is new.
- Changed: the draft no longer blocks a retry after a reset and asks no
  change of C-007. It keeps a visitor's corrections out of this project's
  servers, as the recommended answer to OQ-023. The other way, with P-005
  and P-006, stays open for the owner.
- Changed: OPEN_QUESTIONS.md. OQ-022 to OQ-024 reworded with a
  recommendation each; OQ-025 added (what a read costs); notes on OQ-011,
  OQ-018, OQ-020 and OQ-021; P-004 to P-006 put in the template's form.
  P-003's status corrected: it was applied as D-075.
- Changed: STATUS.md back to the template the site reads: the phase is
  "Spec", with "Now", "Next" and "Blocked on".
- Removed: the "Checkpoint" note the first draft added to BRIEF.md. The
  brief is approved and is unchanged from 2026-12-08; what was settled
  since is in STATUS.md.
- Added: a first draft of SPEC.md, R-001 to R-012, with OQ-022 to OQ-024
  and P-004 to P-006, written with another tool on the owner's instruction
  (workspace pull request 347).
- Decided: OQ-017, one approval step. The owner's "One step", given in the
  `odoo-copilot` session's chat for its OQ-026 and relayed by the
  coordinating session: the reviewer's acceptance in this project's queue is
  the approval of the write. BRIEF.md still lists OQ-017 as open for the
  spec; the brief is approved and is not edited for this.

## 2026-12-08

- Decided: BRIEF.md approved by the owner in the `doc-intake` session's chat
  ("Approve the brief"), after being shown the eleven answers the session
  had given under "you can answer them for me". The approval confirms them.
- Changed: BRIEF.md rewritten from the decisions in ../shared/DECISIONS.md as
  they stand today (D-001 to D-074): purpose, goals G-1 to G-7, non-goals,
  constraints, what the project depends on, and an order of delivery. Still
  a draft.
- Added: open questions OQ-012 to OQ-021, each with a recommendation.
- Changed: OQ-009 and OQ-010 resolved from decisions the owner has already
  made (models: D-003, D-027, D-042, D-043, D-050 to D-053; language: D-001,
  D-053).
- Decided: OQ-001, OQ-003, OQ-004, OQ-006 to OQ-008 and OQ-012 to OQ-016 are
  settled by the session's recommendations. The owner, asked them in chat,
  answered "you can answer them for me". They are confirmed by the
  approval of the brief, recorded above.
- Added: proposals P-001 to P-003 for `shared/` (D-049, SQ-016, who owns the
  review pages).
- Changed: STATUS.md, phase Brief.
- Fixed: CLAUDE.md no longer says every contract is Proposed.

## 2026-12-03

- Added: repository initialized with CLAUDE.md, BRIEF.md (draft), STATUS.md,
  CHANGELOG.md, OPEN_QUESTIONS.md and docs/adr/.
- Added: SPEC.md (not started), and the spec gate between brief and design
  (D-019).
- Decided: cross-project decisions D-004 to D-019 recorded in
  ../shared/DECISIONS.md; the ones that bind this project are listed in
  CLAUDE.md and BRIEF.md, and the open questions they answer are resolved.

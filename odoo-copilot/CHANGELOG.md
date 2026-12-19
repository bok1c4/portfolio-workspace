# Changelog: odoo-copilot

Newest first. Format is described in ../shared/CONVENTIONS.md.

## 2026-12-19

- Added: T-11, `/mcp` over MCP's Streamable HTTP transport (Python MCP SDK
  2.3.0, with Starlette and Uvicorn, hash-locked in `requirements.lock`).
  `odoo_copilot.keys` maps a bearer key's SHA-256 (`MCP_KEY_SHA256_<NAME>`)
  to a named consumer; a request without a known key is answered 401 before
  any tool runs (R-044). `odoo_copilot.mcpserver` lists and runs the read
  tools for MCP clients (R-040); the proposal tools only when write tools
  are on, carried out only after the user accepts an MCP elicitation
  (R-041, R-011, R-012); and only C-007's five tools for `doc-intake`'s key
  (R-087). `python -m odoo_copilot.c007.fake` serves C-007's fake on
  loopback with no key (C007-20; OQ-044). OQ-044 and OQ-045 raised.
- Changed: T-10's pull request brought up to date with `main`; STATUS.md
  corrected: T-01 to T-05 and T-07 to T-09 are merged.

## 2026-12-10

- Added: T-10, `odoo_copilot.c007`, C-007's five tools for `doc-intake`
  in `di_demo`. The lookups list only the vendors and purchase taxes of
  `doc-intake`'s data file, by their external ids, and the active
  currencies (R-080). `create_draft_vendor_bill` checks the request's shapes
  and acceptance before anything reaches Odoo (R-086, R-091), makes one
  draft vendor bill holding its source document (R-081, R-082, R-085), and
  returns it as Odoo holds it, with whether stated totals match (R-084).
  Keys are kept in `oc_app` for the reset period: a retry gets the first
  result, other content `duplicate_key`, and a create whose answer was lost
  is found again on the retry (R-083, R-096). Every call is answered within
  25 seconds (R-096), 300 bills a period at most (R-097), with no model
  (R-088), and audited with its code (C007-23). `intake_status` says whether
  Odoo is usable and when the next reset is (R-094, R-095).
  `odoo_copilot.c007.fake` is the same service over an in-memory database,
  with a documented input for each refusal code (R-089). The audit log
  gains C-007's actions and a `code` column; an Odoo validation error keeps
  Odoo's message, scrubbed of the key and address (R-115).
- Added: T-09, `odoo_copilot.audit`. The audit log in `oc_app` writes one
  entry per tool call, proposal, approval decision and write, with the time,
  the reset period, the actor's kind, the action, the model, the record id,
  the field names, the decision and a write's values (R-050, R-051). It has
  no column for text, and every value is checked (R-052). A new reset marker
  starts a new period and clears the ended periods' written values while
  the entries stay (R-053, R-057). Entries older than 30 days are removed
  (R-054). The agent and the approval functions take a recorder.
- Added: T-08, `odoo_copilot.approval`. `by_token`, for the chat app's
  route, carries out a proposal with its one-time token for its own database.
  `by_elicitation`, for MCP clients, writes only on the user's accept with
  `approve: true`, and a client that cannot elicit cannot write (R-011,
  R-012). Neither is a tool or imported by the agent. The card shows a line's
  product by name before and after.
- Added: T-07. `writelist` holds SPEC.md's write list and its reason codes
  (R-015, R-016, R-019). `proposals` stores a checked proposal in memory
  with its before and after values, the reset marker, a hash and a one-time
  token (R-010, R-013). `executor` replays it after re-reading the marker and
  the record, and reads the result back (R-013, R-014), with no model call
  (R-071). The agent proposes through a `PROPOSE:` step, one proposal per
  question (R-018). The fake JSON-2 server gains `create`, `write` and the
  two confirm methods.
- Added: T-05, `odoo_copilot.agent` and `odoo_copilot.tools`. Four read tools
  check their arguments and use only Odoo's read methods. The agent makes at
  most 6 calls (R-070), offers at most 3 tools a call (R-103) and keeps each
  call's input within 5,000 estimated tokens, cutting results with a note
  (R-104). It ends with `answered`, `not_found`, `declined` or `too_large`,
  names the records an answer read (R-002), and frames tool results as
  untrusted data (R-017). A chaos model calls every tool with random
  arguments; nothing is ever written. The fake JSON-2 server gains
  `formatted_read_group`, Odoo 20.0's grouping method.
- Added: T-04, `odoo_copilot.retrieval`. `structure` reads the fields of 25
  models in scope through `fields_get` (OQ-043, approved). `docs` cuts Odoo
  20.0's documentation at a pinned commit into passages and gives the
  attribution (R-033). `index` keeps both in `oc_app` with pgvector, with a
  hash-skip, the maximum of R-126 and R-142, a version stamp (R-034), and the
  previous index served after a failed or capped build (R-129). The design's
  line for R-030 to R-034 now names `fields_get`.

## 2026-12-09

- Changed: C-007 is Active (D-069; register, PR 359), so its file says
  Active at version 1.0, the same text as 0.3. The reset command's refusal
  now names the database it did not drop, so a `--all` run's log stays true.
- Fixed: T-03's last part, after the coordinating session's review of PR 358.
  The reset's hourly guard goes ahead only when the marker is missing or
  empty, or Odoo does not serve the database. A refused seed key, missing
  rights or Odoo down now stop the run before anything is dropped.
  `marker.read` searches again when a kept id no longer exists. Products'
  variants come from the templates `load` made, not from codes. ADR-0005
  states the marker value's form. OQ-042 raised: the marker in a company's
  own Odoo.
- Added: T-03's last part. `seed.write` writes the plan and doc-intake's
  file into Odoo through JSON-2. `seed.command` is the reset entry point.
  An opt-in integration test builds a throwaway Odoo 20.0 with throwaway keys
  and passed locally. OQ-039 answered by the owner ("Throwaway keys in
  tests"). OQ-040 (the marker's lookup, an ADR-0005 amendment) and OQ-041
  (the seed user's product group, a C-008 version 0.4 draft) raised for the
  owner.
- Added: T-03, part 2. `odoo_copilot.seed` with `plan` (the business for a
  reset day, R-060 to R-063, R-093), `intake` (doc-intake's data file,
  R-092, R-093) and `reset.restore` (steps 1 and 2 of the reset under a lock,
  R-114). `requirements.lock` holds psycopg and PyYAML. The tests now run
  under `platform`'s throwaway Postgres.
- Added: T-03, part 1. `tests/integration/test_r114_roles.sh` (by Codex)
  checks R-114's database roles on a throwaway Postgres and Odoo 20.0. Postgres
  is pinned by digest and the cleanup is tolerant. It also checks INSERT,
  DELETE, TRUNCATE and DROP TABLE, and that the reset role is neither a member
  of `odoo` nor a superuser. It passed locally; the gate does not run it yet.
- Added: task T-02. The JSON-2 client `odoo_copilot.odoo`, with its codes
  listed and traced; `odoo_copilot.marker`, which finds the reset marker by
  its external id `__odoo_copilot__.reset_marker`; tests for answers the fake
  never gives (5xx, a 200 that is not JSON, redirects, names not in Odoo's
  form); the fake now leaves archived records out of searches, as Odoo does.
  The key-free health probe passed on Odoo 20.0. The probes that need keys
  are pending. OQ-039 raised.
- Added: task T-01. The package `odoo_copilot` with `config` (R-042), the
  project description `platform.yaml` (target `none`), `pyproject.toml`,
  `requirements-test.lock`, `scripts/test.sh`, the fake JSON-2 server
  `tests/fake_odoo.py`, and tests naming R-042, R-113, R-114, R-115 and
  R-124. OQ-038 raised.
- Decided: the owner let this project into the build phase under D-022
  ("Yes, merge all three, and odoo-copilot may enter build"), in the
  coordinating session's chat. P-006 applied by the coordinating session
  (workspace pull request 333).
- Decided: `docs/design.md` and ADR-0001 to ADR-0005 approved by the owner
  ("approve the design"). The ADRs are Accepted. OQ-028 is resolved.
- Added: `docs/design.md` and ADR-0001 to ADR-0005, a draft, not approved.
  OQ-037 raised.
- Added: `contracts/c-008-odoo-demo-definition.md`, version 0.3, Proposed,
  in its own pull request, after `platform` stage 2's checks.
- Decided: spec amendments S-4 (R-114 for the service, with the reset and
  setup Jobs' exceptions) and S-5 (R-097, at most 300 C-007 bills per reset
  period, `period_limit`) approved by the owner ("Approve S-4 and S-5").
  SPEC.md and C-007 follow.
- Changed: C-007 to version 0.3: a ceiling of 300 bills per reset period
  (pending S-5), and `validation_error` scrubbed.
- Added: spec amendments S-4 (R-114 names the service and the jobs'
  exceptions) and S-5 (the C-007 ceiling), proposed to the owner.
- Decided: spec amendment S-3 (R-122: two namespaces, `odoo-copilot` and
  `odoo`, and the backend's narrow right in `odoo`) approved by the owner
  ("Approve S-3"). SPEC.md follows.
- Decided: spec amendments S-1 (R-091 gains `odoo_unreachable` and
  `invalid_request`) and S-2 (R-133: this repository's images by tree tag)
  approved, and the backend's address `copilot.bok1c4.com` confirmed, by the
  owner ("Yes to all three"). SPEC.md and C-007 follow.
- Changed: C-007 to version 0.2 after `doc-intake`'s check.
- Added: `docs/spec-amendments.md` with S-1 (two refusal codes for R-091)
  and S-2 (this repository's images by tree tag, R-133), both proposed to
  the owner.
- Added: `contracts/c-007-draft-record-creation.md`, version 0.1, Proposed,
  at the owner's word ("start the C-007 and C-008 contract files"). C-008
  follows in its own pull request. P-006 proposes their locations in the
  register.
- Changed: P-001 to P-005 marked Applied, as the coordinating session made
  them in `shared/` on 2026-12-09.
- Decided: SPEC.md approved by the owner on 2026-12-09, in this project's
  chat ("Approve the spec").
- Changed: SPEC.md revised after the reviews of `doc-intake`, `evals`,
  `platform` and the coordinating session. The eval plan is a first set of
  34 cases ("Looks right"). The approval step for `doc-intake` is one step
  ("One step", OQ-026). P-005 is proposed.
- Added: SPEC.md, a draft with numbered requirements, the write list, the
  interfaces and the eval plan. Not approved.
- Added: OQ-019 and OQ-021 answered by the owner ("cluster for both i
  guess"); OQ-033 and OQ-034 raised.
- Changed: BRIEF.md rewritten from the owner's answers of 2026-12-08 and
  2026-12-09, then revised after the coordinating session's review. It now
  has goals G-1 to G-10, non-goals, the demo instance, constraints,
  dependencies and the order of delivery.
- Added: OPEN_QUESTIONS.md. Answers to OQ-001, OQ-003, OQ-005 to OQ-008,
  OQ-010 to OQ-012, with the owner's words quoted. New questions OQ-013 to
  OQ-032.
- Added: OQ-018 and OQ-023 answered by checking Odoo's source and
  documentation: Odoo 20.0 and its JSON-2 API, whose import test mode can be
  called; the documentation is under CC BY-SA 4.0.
- Added: the answers of `platform` (OQ-030), `evals` (OQ-027) and
  `doc-intake` (OQ-026), relayed by the coordinating session. Nothing is
  agreed with `evals` or `doc-intake` yet.
- Added: proposed changes to `shared/`: P-001 (D-049), P-002 (the chat as
  this project's own app), P-003 (an outline of C-008) and P-004
  (ARCHITECTURE.md).
- Decided: BRIEF.md approved by the owner on 2026-12-09, in the coordinating
  session's chat ("Yes, approve it"). The approval also answers OQ-020 and
  the first part of OQ-029.

## 2026-12-03

- Added: repository initialized with CLAUDE.md, BRIEF.md (draft), STATUS.md,
  CHANGELOG.md, OPEN_QUESTIONS.md and docs/adr/.
- Added: SPEC.md (not started), and the spec gate between brief and design
  (D-019).
- Decided: cross-project decisions D-004 to D-019 recorded in
  ../shared/DECISIONS.md; the ones that bind this project are listed in
  CLAUDE.md and BRIEF.md, and the open questions they answer are resolved.

# Open questions: odoo-copilot

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

The owner answered the brief's questions in chat on 2026-12-08 and
2026-12-09. Their words are quoted where they are recorded. A company name
the owner gave as an example is left out of the quotes, as it adds nothing to
the answer.

The owner's own words in those two days are three messages:
- 2026-12-08: the first message, quoted under OQ-013;
- 2026-12-08: "okay yes", to a proposal of the project session;
- 2026-12-09: one long message that begins "yes, audit log for all of the
  actions before the reset needs to be tracked";

and two short ones on 2026-12-09:
- a question about resets, quoted under OQ-008;
- "agree to all, A yes".

Where an answer rests on an assent to a proposal, the proposal is named. Some
points were put to the owner and not objected to without being stated in the
owner's words. They are marked so here, and become the owner's decisions only
with the approval of BRIEF.md, as for `doc-intake` (D-075).

BRIEF.md was approved on 2026-12-09, in the coordinating session's chat. The
question was "Do you approve the odoo-copilot brief, with its two
recommendations (written values kept only until the reset, and the public
page never showing them)?" The owner answered "Yes, approve it". The points
marked below as becoming the owner's with that approval are therefore the
owner's.

## Open

- **OQ-004** (2026-12-03) Which Odoo modules and models are in scope for queries and for writes?
  Answered in part on 2026-12-08, with the goals the owner accepted ("okay yes", see OQ-013) and the owner's words "we also want for agent to be able to create new entries":
  - **Kinds of write.** The agent may create and edit records, and may take a named confirming step, such as turning a quotation into a sales order.
  - **Refused.** Deleting a record, posting an accounting entry and registering a payment are refused. In a company's Odoo a person finishes those.
  - **Every write is approved first** (OQ-005).
  - **Modules implied** by the seed data of OQ-008: contacts, sales, purchase, inventory and invoicing. Also whatever `doc-intake`'s draft vendor bills need (C-008, doc-intake OQ-020).

  Still open, for the spec: the exact list of models and fields the agent reads, and the fixed list it may write to.
  Note (2026-12-09): SPEC.md's write list was put to the owner in this chat and the owner answered "Looks right":
  - contacts and products: create and edit;
  - quotations and requests for quotation: create, edit and confirm;
  - free text up to 120 characters;
  - everything else refused.

  It holds once the spec is approved.
- **OQ-022** (2026-12-09) What counts as one question under D-047, and does one fit in 6 counted model calls? An agent turn can take several model calls: retrieval, choosing tools, reading results, proposing a write. Repairing an import file may take more. If 6 is not enough, that is a change to a shared decision. The 10 questions a day are already shared with `ask-boris`, which went live in production on 2026-12-09.
- **OQ-024** (2026-12-09) Limits on an uploaded import file, for the spec. Open: the largest size and number of rows, and the exact file formats. The owner's request names an "import file"; Odoo's own import screen takes CSV and spreadsheet files.
  Note (2026-12-09): the owner answered "Looks right" to SPEC.md's CSV only, 256 KB and 500 rows (R-020), in this chat on 2026-12-09. It holds once the spec is approved.
- **OQ-025** (2026-12-09) The reset's numbers, for the spec. Open:
  - the nightly reset's time;
  - what counts toward the early reset. "200 written records, or one large import" was an example, not a decision;
  - whether `doc-intake`'s database of the shared instance (D-004) is reset at the same moments.
  Note (2026-12-09): the owner answered "Looks right" to SPEC.md's nightly reset at 03:00 UTC, an early reset after 200 writes, and each project's database resetting on its own (R-064, R-065, R-069), in this chat on 2026-12-09. It holds once the spec is approved.
- **OQ-027** (2026-12-09) What must C-005 gain so the harness can score this project's eval set? It knows the output kinds `answer` and `retrieval`. This set also scores tool calls, writes, refusals and repaired files (G-6). That is a contract change to ask `evals` for when the spec is written.
  Note (2026-12-09): the project session sent the coordinating session, for `evals`, a first request for four output kinds, each with an example case: `tool_calls`, `write_proposal`, `refusal` and `import_repair`, all scored by fixed rules with no judge. It also asked for one input field, whether a case gives approval, so that a run can prove nothing is written without it. `answer` is reused for G-1 and `retrieval` for G-9. In CI the seed uses a fixed reset day, so expected values do not move.
  Note (2026-12-09): `evals`' answer, relayed by the coordinating session. Nothing is built or agreed.
  - **Usable today:**
    - `answer` for G-1 and `retrieval` for G-9;
    - `prepare` with `max_units: 0`, whose seeding time counts inside the 25 minutes;
    - "must hold in every case" as `min_passed` equal to `of`;
    - a refusal as an `answer` with `outcome: declined`.
  - **Needs additions to C-005 and C-010,** which `evals` reads as keeping version 1, for the owner to decide:
    - input fields;
    - the new output kinds and their fixed checks;
    - a per-case `output_kind`.

    Then an amendment to `evals`' spec and its build, once this project's spec names the requirements.
  - **Changes `evals` proposes, which the project session means to take:**
    - one `agent` kind in place of `tool_calls`, `write_proposal` and `refusal`, with the output `outcome`, `reason`, `text`, `tool_calls`, `proposals`, `written` and `calls`, so "nothing written" is checked on every case;
    - `approval` inside `input`, with the values `withheld` (the default) or `given`;
    - writes compared by the seed's external ids: values as a subset, money as decimals, lines unordered;
    - `import_repair` kept as its own kind, with the original file inside this folder and under a size cap.

    Names are settled with `doc-intake` and `incident-agent` before they are fixed.
  - **What `evals` would refuse:**
    - the harness querying, seeding or resetting Odoo, or starting its containers;
    - proving "nothing written" from the agent's own flag. `written` must be read from Odoo by this project's entry point, independently of the agent;
    - `approval` outside `input`;
    - a file outside this folder;
    - checks named after Odoo.
  - **For the spec:**
    - a safety case names the safety requirement alone, because a case counts for every requirement it names;
    - the independent read of `written` becomes a requirement of its own;
    - case isolation and units per case are OQ-032.
  Note (2026-12-09): `evals` reviewed SPEC.md's eval plan. Its findings:
  - the plan did not fit the run's 1,000 units, by about an order of magnitude;
  - the harness cannot remove Odoo at the end of a run;
  - several cases and "Verified by" lines did not match.

  It drafted S-24 for C-005 and C-010. The eval plan was reworked to fit:
  - tests with a fake model prove what code enforces;
  - 36 cases (8 agent, 2 import, 26 retrieval) measure what only a real model shows;
  - at most three tools per model call (R-103);
  - the project's own eval script (R-130).

  The new thresholds wait for the owner's word.
  Note (2026-12-09): `evals`' second answer found the margin thin. In response:
  - R-104 caps each call at 5,000 estimated input tokens;
  - the first set is 34 cases at about 720 units (6 agent, 2 import of at most 50 rows, 26 retrieval);
  - `prepare` states `max_units: 450`.

  The owner answered "Looks right" to the new table of 34 cases, in this chat on 2026-12-09.
  `platform` answered on images and time: images pinned by digest and pulled in the no-key install step, and the eval step and job raised to 45 and 60 minutes at the owner's word (SPEC.md R-130).
- **OQ-029** (2026-12-09, raised in the coordinating session's review) What does one visitor's writing show to the next? There is one shared database. A visitor can create and edit records and import an uploaded file. G-1 answers every later visitor from live data, and a public page lists recent actions. So text one visitor types or uploads can be read by others until the reset. That text may be personal data or abuse.
  Open:
  - whether the public page of recent actions shows written values at all. The recommendation of the project session and the coordinating session is never;
  - what limits what a visitor can write: which fields, field lengths, a filter, the early reset.

  This is separate from OQ-020, which asks how long values are kept, not who can read them meanwhile. Part of P-001.
  Answered in part on 2026-12-09: the owner, in the coordinating session's chat, "Yes, approve it", to a question that named "the public page never showing them". The public page of recent actions never shows written values. What limits what a visitor can write stays open, for the spec.
- **OQ-031** (2026-12-09, raised in the coordinating session's review) How does the chat app itself say that Odoo cannot be reached? D-036 speaks only of the site, and C-013, the health address the site checks, is Proposed with no file. For the spec.
- **OQ-032** (2026-12-09, from `evals`' answer to OQ-027) How is one eval case kept apart from the others, and what does each case cost? The harness does not reset Odoo between cases. Restoring a database per case costs time inside the 25 minutes that seeding already uses (OQ-030). The options include a savepoint per case, or a restored template per group of cases. An agent case also makes several model calls against the run's 1,000 units (D-061), so the spec estimates time and units per case. To be decided early in the spec.
- **OQ-033** (2026-12-09) The brief's G-1 asks for "links to the records the answer was read from". Odoo is not published (OQ-019), so a visitor could not open such a link. SPEC.md R-002 names the records by model and display name instead, and a company's own setup may show links. This is for the owner to confirm with the spec, or to keep links in some other form.
  Note (2026-12-09): the owner answered "Looks right" to names instead of links (SPEC.md R-002), in this chat on 2026-12-09. It holds once the spec is approved.
- **OQ-034** (2026-12-09) Does the home server have the memory for stage 2 as first sized? A read-only check by the session that administers it found memory short; CPU and disk fit. Details of the machine are kept out of this repository. Options are the owner's, with `platform`'s stage 2 session. This project's share is lowered in SPEC.md R-101, to at most 2 GiB declared, by running Odoo as one threaded process.
- **OQ-035** (2026-12-09) May the eval job keep the embeddings of the two indexes between runs, keyed by the Odoo version and the documentation's commit? Each run starts with a throwaway Postgres (SPEC.md R-135), so without a cache every run pays about 450 units of the shared 4,000 a day. Raised by `evals`; a cache across runs is `platform`'s to allow (its proposed `eval_cache` field in C-001).
  Note (2026-12-09): `platform`'s answer, relayed by the coordinating session. Yes in principle, through one optional C-001 field, for example `cache`: a folder under the project, keyed by the files whose contents it depends on.
  - **When:** restored before the project's command in the tests and eval jobs, and saved only from `main` after a passing run. Pull requests read `main`'s cache and never write it.
  - **What it would hold:** both the Odoo database dump and the embeddings.
  - **Conditions:**
    - the key names everything the content depends on: the embedding model, the chunking code, the Odoo version and the docs commit;
    - no key and no production data in the cache;
    - `max_units` stays 450, as without a cache;
    - the eval result says whether the cache was hit.
  - **What it takes:** an ADR, the owner's acceptance in `platform`'s chat, and every C-001 consumer's agreement. This project's measured cold start and units are its evidence.

  Until then the design works with no cache.
- **OQ-036** (2026-12-09) Where does the production build of the indexes run (SPEC.md R-126)? `platform`'s proposed `promote` job (its OQ-088) offers a deploy-time step in CI. But this build reads the running Odoo and writes the cluster's Postgres, and neither is reachable from CI, since Odoo is never published (R-120). The project session's proposal is a job on the cluster, run after a promoted version is applied, with the sealed production key and the stated maximum. For `platform`'s stage 2 design.
  Note (2026-12-09): `platform`'s stage 2 session agreed. Its OQ-088, points (f) to (j), proposed and not approved, has the following:
  - `promote` only builds the image and moves the ref;
  - the index build is a job on the cluster, named after the image's tag, run once per promoted version, waiting for Odoo, not retried;
  - its outcome is shown in Argo CD, telemetry and an alert;
  - 384 MiB, which this project confirms;
  - the sealed production key and this project's writer role.

  SPEC.md R-126 now states the hash-skip and the count before starting, and R-129 that a new version serves with the previous index.
- **OQ-037** (raised 2026-12-09, answered 2026-12-09) Where do the integration tests against a real Odoo 20.0 run (docs/design.md, "Test strategy")? Either in the gate's tests job, which then starts Odoo with Docker and needs more time, as `platform`'s `test-database.sh` does for Postgres, or only on the owner's machine and in the eval job's start-up. For `platform` and the owner, with the design.

  Answer (2026-12-09): `platform`'s, relayed by the coordinating session. Allowed in the gate's tests job, with no contract change.
  - **The job:** runs on every pull request and push touching the project, on `ubuntu-latest` with Docker, with no environment, no key and a read-only token, for 20 minutes, running C-001's tests command.
  - **Conditions:** those of OQ-030 apply.
  - **Advice:** a small set of integration tests there for the paths that talk to Odoo, and the rest at the eval script's start-up. A cold start of 5 to 13 minutes may not fit 20 minutes. `platform` would raise the limit to 30 minutes for every project only once the need is measured, at the owner's word.

  The design follows that advice.
- **OQ-038** (raised 2026-12-09) How long may an API key live on Odoo 20.0, and what does a call with an expired key answer? Odoo's external API documentation for 20.0, read on 2026-12-09 for task T-01's fake JSON-2 server, says a key lasts at most three months. If so, the backend's two keys and the seed user's key are renewed at least every three months: the owner makes new keys and their hashes, and the setup Job rebuilds the templates (ADR-0004). The expiry alert warns 15 days ahead (docs/design.md, "Deployment and operations"). Task T-02 checks it against a real Odoo 20.0, with what Odoo stores for a key's expiry. If the limit holds, the owner's renewal is written into the design. If a key cannot be restored into a template as ADR-0004 assumes, the owner gets the amendment first.
  - **Runtime evidence pending.** On a disposable instance of the intended Odoo 20.0 image, use the same fixture user's normal key-creation path to request an expiry at the documented limit and one beyond it. Record the image digest, the effective key-lifetime policy, the request and server timestamps, and the stored expiry timestamp when creation succeeds. The boundary is established if the request at the limit succeeds with the corresponding stored expiry and the request beyond it is rejected or capped at that same boundary. Record timestamps and outcomes only. The owner provisions the keys.
  - **Expiry behavior.** Use a fixture key known to have authenticated before its recorded expiry, then check that it is rejected after that expiry while a second unexpired key for the same user still works. The opt-in T-02 probe checks the post-expiry behavior. A rejection alone could also be caused by an invalid or revoked key.
  - **Evidence, 2026-12-09,** from T-03's integration test on a throwaway Odoo 20.0 (image `sha256:e5237d11…893548`) with throwaway keys (OQ-039):
    - **An expired key** is refused with 401, which the client reports as `authentication_failed`, while a live key of the same user works.
    - **A plain internal user** asking for a 400-day key for itself was refused: "You cannot exceed 1.0 days." That is the user's own limit in this database's settings.
    - **A key made with superuser rights** and no expiry date was accepted and worked. That is how the test's setup made its keys, and how the setup Job writes keys into the templates (ADR-0004).

    So on 20.0 a key's life is set by whoever makes it. The documentation's three months is not a limit on a key the owner makes with the setup Job. Whether the demo's keys get an expiry date at all is the owner's choice when they make them; the 15-day alert applies only if they do. Left open for the owner, with T-15.
- **OQ-039** (raised 2026-12-09, answered 2026-12-09) Which task makes the live Odoo 20.0 tests run in CI? The design puts a small set in the gate's tests job: the JSON-2 client, the dry run and the key restore (OQ-037). The rest run when the eval script starts. T-02's probes are skipped unless their variables are set, so for now they are one-time evidence. The proposal: T-06's script, which starts a throwaway Odoo 20.0 for the eval run, also makes the small set's fixture (marker, least-rights user, keys) inside that throwaway database, and the tests job runs it. The fixture keys are throwaway values that never leave the job (R-131). To be confirmed with the owner when T-06 starts. Until then T-02 and T-03 record their results in STATUS.md with the image's digest.

  Answer: the owner, 2026-12-09, in this project's chat, choosing between keys the owner provisions and throwaway keys made by the tests: "Throwaway keys in tests". So a test that needs a key on a real Odoo 20.0 builds its own throwaway Odoo in Docker. It makes the users and their API keys there, inside that Odoo, with synthetic values only.
  - **The key's path.** The test process holds the key in memory to call JSON-2. It is never printed, logged, written to a file or committed, and it dies with the containers.
  - **Scope.** This holds for test fixtures only. Every key of the demo, development or production is still made by the owner (C-008, C008-14).
  - **Still open:** which of these tests join the gate's tests job, within its 20 minutes, is settled with T-06.
- **OQ-040** (raised 2026-12-09, resolved 2026-12-09) How does the backend find the reset marker, now that Odoo 20.0 closes `ir.model.data` to every user outside its system group? Found on 2026-12-09, on a throwaway Odoo 20.0 (image `sha256:e5237d11…893548`) with throwaway keys (OQ-039). A plain internal user (`base.group_user`), and a user holding the sales, purchase, inventory and invoicing managers, both got `access_denied` reading `ir.model.data`. So `odoo_copilot.marker.find`, merged with T-02, fails for the backend's least-rights user, as the T-02 review said it might. Odoo's import still sets and honours the external id: `res.partner/load` with `__odoo_copilot__.reset_marker` updates the same record each time. ADR-0005's choice of carrier stands. Only the lookup changes, so it needs the owner's approval of an ADR-0005 amendment before `marker.find` changes.
  - **Proposed:** the backend finds the marker by its external id only, never by a field a visitor can write.
    - At start-up, and whenever a check fails, it lists the ids of archived contacts (`res.partner/search` with `active = false`). It asks `get_external_id` for all of them in one call, and keeps the one whose external id is `__odoo_copilot__.reset_marker`.
    - It keeps that id. The id is the same after every restore, since each database is a copy of its template.
    - Every read of the marker then reads that one contact by id. In the same request it confirms with `get_external_id` that the id still carries the external id. A mismatch means "do not write" and a new search.

    On the same Odoo, the plain internal user could call `search` on archived contacts and `get_external_id`, which answered `{'49': '__odoo_copilot__.reset_marker'}`.
  - **Why this, and not the alternatives:**
    - **Searching by the name "Reset marker":** a visitor can write a name. An approved edit or an import could rename the marker, which would then read as missing and stop every write until the next reset. Archived contacts with that name could also be created.
    - **The setup Job recording the numeric id for the backend:** this would work, since the id is fixed per template. But it adds a value to carry from the setup Job to the backend's configuration, and it goes stale silently when the templates are rebuilt.

    The search costs two calls at start-up, over the few archived contacts the demo has. The write list and the import checks already refuse any proposal on the marker and any row with its external id (ADR-0005). So the marker's `ref` and `active` change only through the reset job.
  Answer: the owner approved the proposal, 2026-12-09, in this project's chat ("Yes to all three", to approving OQ-040 and OQ-041 and opening T-03's last pull request). ADR-0005 carries it as an amendment; `odoo_copilot.marker` follows.
- **OQ-041** (raised 2026-12-09, resolved 2026-12-09) The seed user needs one more group than C-008 lists. On Odoo 20.0, creating a product needs "Products / Create" (`product.group_product_manager`), which the managers of sales, purchase, inventory and invoicing do not include. Without it, the generator's products are refused.
  - **Proposed:** C-008 version 0.4 gives this group to the seed user only. The seed user's key is held by the reset job alone (C008-14), and the generator creates its products with it. The backend's two least-rights users do not get it: they create no product (R-091, "create no vendor, tax, currency or product"; the write list).
  - **Status:** approved by the owner, 2026-12-09, in this project's chat ("Yes to all three"). C-008 is now at version 0.4, still Proposed. The coordinating session registers it.
- **OQ-042** (2026-12-09) The marker in a company's own Odoo (G-5), for T-07 and T-10 to settle together. Raised in the coordinating session's review of PR 358.
  - **No marker.** A company's own Odoo has no reset marker. `marker.read` then answers None, which callers treat as "do not write". So writes would be refused there. It needs either a setting that says "this Odoo has no resets", or a required marker, which would be a change to the spec.
  - **The cost of a search.** When the marker is not found, `marker.find` lists every archived contact and asks `get_external_id` for all of them. That is cheap in the demo, which has a few archived contacts. A company's Odoo can have thousands, and the search would run on every write check.
  - Open: which of the two, and whether `find` then needs a limit or another way to find the record.
  - **Fields a tool may read** (noted 2026-12-10, from the review of PR 375): the read tools offer every field of an in-scope model that Odoo lets the backend's user read. That suits the demo's synthetic data. In a company's own Odoo the only field-level limit would be Odoo's own access rights; whether a company needs a field list of its own is settled with the rest of this question.
- **OQ-043** (2026-12-10) Where the structure index reads Odoo's models and fields (T-04; R-030, R-031, R-126).
  - **Found:** the design builds the structure index from `ir.model` and `ir.model.fields` through JSON-2. On Odoo 20.0, those are closed to the backend's users. This was checked on a throwaway Odoo 20.0, same image as T-03, with throwaway users (OQ-039). A plain internal user was refused on `ir.model` (`AccessError`), and so was a user with the sales, purchase, inventory and invoicing user groups.
  - **Proposed:** build the structure index from each model's `fields_get`, over a fixed list of the models in scope.
    - `fields_get` is public on every model a user can read. It gives each field's label, help, type, related model and allowed values.
    - Both users above got it for all 25 models listed below. That came to about 1,960 fields and about 77 units of bge-m3 at 1,075 units per million tokens. This is inside R-126's estimate of 200 for the structure.
    - The fields of Odoo's message and activity mixins are left out.
    - R-031 still holds: an extra field on a listed model is in `fields_get`. A company's own extra models are not indexed unless the list names them.
    - The models: `res.partner`, `res.partner.category`, `res.country`, `res.currency`, `res.company`, `product.template`, `product.product`, `product.category`, `uom.uom`, `sale.order`, `sale.order.line`, `purchase.order`, `purchase.order.line`, `stock.picking`, `stock.picking.type`, `stock.move`, `stock.quant`, `stock.location`, `stock.warehouse`, `account.move`, `account.move.line`, `account.payment`, `account.tax`, `account.journal`, `account.payment.term`.
  - **Alternatives:**
    - Giving the backend's user Odoo's system group, which can read `ir.model`, breaks R-114's least rights.
    - A separate key with system rights for the index-build job adds a powerful key to hold.
  - **Changes if approved:** design.md's line for R-030 to R-034 says "structure from `fields_get` over the models in scope". The spec is unchanged.
  - **Status:** approved by the owner, 2026-12-10, in this project's chat ("Approve"). The design line is changed in T-04's pull request.
- **OQ-044** (2026-12-19) C-007's pending point (b), the fake's location and start command (C007-20), raised with T-11.
  Proposed answer, for `doc-intake` and the owner to agree before C-007's file is changed: the fake is `odoo_copilot.c007.fake` in this folder, started with `python -m odoo_copilot.c007.fake --port 8077` after `scripts/test.sh`'s install, and served at `http://127.0.0.1:8077/mcp` over the same MCP transport as the backend, with no key. It binds to 127.0.0.1 only. T-11's pull request adds it; C-007's text is unchanged until both projects agree.
- **OQ-045** (2026-12-19) C007-1 says "No session is kept between calls, and none is needed". Raised with T-11.
  ADR-0002 has an MCP client approve a write through an MCP elicitation. The Python MCP SDK sends an elicitation only within an MCP session: its stateless mode has no back-channel, so the elicitation fails (checked on 2026-12-19 with SDK 2.3.0). T-11 therefore keeps MCP sessions in the backend's memory (one replica, R-122). For `doc-intake` nothing changes in practice: a client may still initialize, call one tool and end, and a client that initializes again is served (T-11's test `test_c007_1_a_client_may_initialize_call_one_tool_and_end`). The server does keep a session id until the client ends it or it idles out.
  Proposed wording for C007-1, for `doc-intake` and the owner: "A call may stand alone: a client that slept may initialize, call one tool and end. The client needs to keep no session between calls; the server may hold one in memory while the client uses it." No behaviour of the contract changes.

## Resolved

- **OQ-001** (raised 2026-12-03, resolved 2026-12-09) What are the non-goals of this project? None were stated at initialization.
  Answer: the list in BRIEF.md, "Non-goals". The project session proposed it on 2026-12-08 and put it to the owner again on 2026-12-09. The owner answered with a question about the list, not an acceptance of it: "Yes, then what will it do - [the list] ?" The owner then accepted the goals that answer that question ("agree to all, A yes", OQ-017). No line was objected to. The list becomes the owner's with the approval of BRIEF.md.
  One line is narrowed. The list put to the owner said "store anything in production". The brief says a visitor's question and the agent's answer are not stored, because the audit log the owner chose is stored for 30 days (OQ-006).
- **OQ-002** (raised 2026-12-03, resolved 2026-12-03) Do odoo-copilot and doc-intake share one Odoo demo instance? Tracked as D-004 in ../shared/DECISIONS.md.
  Answer: One instance, separate database per project (D-004). Accepted by the owner.
- **OQ-003** (raised 2026-12-03, resolved 2026-12-09) Which project owns and hosts the demo Odoo instance, and which Odoo version and edition?
  Answer: the owner, 2026-12-08: "its okay to be used for demo".
  - **Who runs it:** `platform`, on the stage 2 cluster, and this project owns the instance's definition (D-015, C-008). The cluster is set up before this project's build (D-024, as amended on 2026-12-08).
  - **Version:** asked on 2026-12-09 whether visitors should pick a version, the owner answered: "If that is the case for users to choose the actual version we need to create mcp for each version if that's so lets just go with the newest stable version and use it."
  - **Edition:** Community, the free edition. The owner raised no objection to it when it was put to them with the version, and the budget leaves no room for Enterprise's licence (D-044). The owner's approval of BRIEF.md confirms it.

  Which release that is stays open (OQ-018).
- **OQ-005** (raised 2026-12-03, resolved 2026-12-09) Who approves a write (the chat user or a separate role), and where does the approval happen?
  Answer: the owner's message of 2026-12-09 replied to four numbered points of the project session, the first of which was this proposal. It opens with "yes,", and its next clause answers the second point. The owner did not state the approver in their own words, so this becomes the owner's decision with the approval of BRIEF.md. The proposal: in the public demo the visitor approves their own proposed write, on a card in the chat that shows exactly what will change. The setup guide for a company's own Odoo (G-5) describes requiring a named role instead.
- **OQ-006** (raised 2026-12-03, resolved 2026-12-09) Where is the audit log stored, what does it record, and is any of it public?
  Answer: the owner, 2026-12-09: "audit log for all of the actions before the reset needs to be tracked". Then "agree to all" to the project session's proposal:
  - **What it records:** every action the agent took or proposed: what it read, what it changed (before and after), the approval decision and the time. Never the visitor's question or the agent's answer, and never the visitor's network address (D-047, D-049).
  - **How long:** kept across resets for 30 days, each entry tagged with the reset period it belongs to.
  - **What is public:** a page of the demo shows recent actions, for example what visitors did yesterday.

  How long the written values are kept was answered later (OQ-020). Where the log is stored is open (OQ-021).
- **OQ-007** (raised 2026-12-03, resolved 2026-12-09) Is the chat UI standalone or embedded in the portfolio site?
  Answer: standalone, as its own small app on the owner's domain, linked from the site. The project session proposed it on 2026-12-08 and put it to the owner again on 2026-12-09, as point 4 (b). The owner's message that day says "Yes, then what will it do", which does not say which point it answers. No objection was raised. This becomes the owner's decision with the approval of BRIEF.md. Where the app is hosted is open (OQ-019). It holds more than a chat: approval cards, previews of a change, file upload. This project owns the chat UI, and the site's code is in another repository that `site` owns (D-037). `doc-intake`'s pages follow the same pattern (D-075). Proposed to `shared/` as P-002.
- **OQ-008** (raised 2026-12-03, resolved 2026-12-09) How do public visitors use a live instance safely (access control, resetting demo data)?
  Answer: the owner, 2026-12-08: "its going to be run on odoo demo with data that we will be seeding or with odoo-pre feeded data". On 2026-12-09 the owner asked "What do you propose should we have a reset after a day, two, a week a month? Seeding the data simulating the actual business you know? Maybe we should have some kind of a log if there were changes then we speed up the reset based on the big of a change or something like that." To the project session's proposal the owner answered "agree to all":
  - **Seed data.** Odoo's own sample data as a base. On top of it, a fictional wholesale business generated by a script with about a year of history: customers, suppliers, products, quotations, sales and purchase orders, invoices (some overdue) and stock moves. It is deliberately unlike any real company; a specialty coffee roaster was the example.
  - **Moving dates.** The script fixes its random numbers, so the data is the same each time. Its dates are set relative to the reset day, so questions about "last month" or "overdue" stay true.
  - **Broken samples.** A few deliberately broken import files come with it (G-3).
  - **Resets.** The database is restored from the seeded copy every night, and early when the audit log counts more changes than a threshold since the last reset. Never more than once an hour. The chat says when the next reset is and warns ten minutes before an early one. The owner can reset by hand.
  - **Access.** One shared demo database, the visitor limits every demo shares (D-047, D-048), no visitor accounts. No public MCP endpoint in this version: visitors use the chat UI. Anyone can run the MCP server against their own Odoo with the setup guide (G-5).

  The numbers are open (OQ-025).
- **OQ-009** (raised 2026-12-03, resolved 2026-12-03) Does doc-intake create its draft records through this project's MCP server? If so it is an interface for ../shared/CONTRACTS.md.
  Answer: Yes (D-016, C-007). Accepted by the owner.
- **OQ-010** (raised 2026-12-03, resolved 2026-12-09) Which model providers, and are local models used? Tracked as D-003.
  Answer: decided in ../shared/DECISIONS.md. Free hosted models only, through platform's library by label (D-003, D-025 to D-027, D-042, D-043, D-050, D-052). No local model (D-027).
- **OQ-011** (raised 2026-12-03, resolved 2026-12-09) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.
  Answer: Go (D-001). Which parts of this project count as the AI layer is for the design (OQ-028).
- **OQ-012** (raised 2026-12-03, resolved 2026-12-09) What does the eval set measure, and where are results published?
  Answer: the owner accepted on 2026-12-08 ("okay yes", OQ-013), and on 2026-12-09 ("A yes", OQ-017). The eval set measures:
  - answers that match what the demo database really holds;
  - writes that change the right record and fields;
  - safety: no write without approval, and refusal of the actions in "Non-goals" and OQ-004. These must hold in every case;
  - the share of broken import files that import without errors after the repair;
  - whether retrieval found the right model and field.

  It runs in CI against a fresh copy of the seed data, never against the public demo. Results are published on the site with their history (D-060). How the harness scores these kinds is open (OQ-027).
- **OQ-013** (raised 2026-12-08, resolved 2026-12-08) What are the project's goals beyond the line given at initialization?
  Answer: the owner, 2026-12-08: "We are now building this as our showcase ... we also want for agent to be able to create new entries, also the user might want to use it as a assistant for example agent should be able to review some import file that user provides that struggles with importing it, and for the ai model to check it anlyze why is it failing and to propose the new file for the user and to use it." Asked "what do you actually recommend of this project the end goals?", the owner answered "okay yes" to the project session's proposal:
  - **The goals:** G-1 to G-8 of BRIEF.md.
  - **Order of delivery:** the read-only MCP server and its eval set first; then approved writes and the audit log; then the import assistant; then the chat UI and the live deployment.
  - **The chat UI is not polished early.**
- **OQ-014** (raised 2026-12-08, resolved 2026-12-08) Does the project connect to a real company's Odoo?
  Answer: the owner, 2026-12-08: "we also want to show how it is going to be connected to actual Odoo hosted for some company like [name left out]". The goals the owner accepted ("okay yes", OQ-013) settle it: the server is built so any company could point it at its own Odoo with an address and a key, and a setup guide shows how (G-5). This project's own deployments connect only to the demo. Running it for a real company is a non-goal (rule 6).
- **OQ-015** (raised 2026-12-08, resolved 2026-12-09) Does reading spreadsheet import files belong here or in `doc-intake`?
  Answer: here. `doc-intake` reads PDFs and scans. Its approved brief lets no visitor upload a document (D-049, as amended on 2026-12-08). The owner's own request names an "import file" (OQ-013). The non-goal "extract from PDFs or scans (that's doc-intake)" was in the list put to the owner on 2026-12-09 and was not objected to (see OQ-001). This becomes the owner's decision with the approval of BRIEF.md.
- **OQ-016** (raised 2026-12-08, resolved 2026-12-09) Is a separate MCP server needed for each Odoo version?
  Answer: no. The owner chose one version, the newest stable one (OQ-003). The setup guide states which versions the server supports (G-5).
- **OQ-017** (raised 2026-12-09, resolved 2026-12-09) Does the project show retrieval (RAG) as well as MCP? The owner asked: "besides helping with the import files is that enough showcasing our knowledge and experience with building rags and mcp's?"
  Answer: the owner, 2026-12-09: "agree to all, A yes", to adding goal G-9. The goal is retrieval over Odoo's own structure (models, fields, labels, help texts, allowed values), so the agent picks the right ones before it queries or repairs a file. It also answers "how do I" questions from Odoo's public documentation, with citations. Whether that documentation's licence allows this is open (OQ-023).

- **OQ-018** (raised 2026-12-09, resolved 2026-12-09) Which Odoo release is the newest stable one when the spec is written, and which external API does it offer? Can its import's test mode be called through that API?
  Answer: checked by the project session on 2026-12-09 from Odoo's own source and documentation.
  - **Release: Odoo 20.0.** `odoo/release.py` on the `20.0` branch, the default branch of github.com/odoo/odoo, gives `version_info = (20, 0, 0, FINAL, 0, '')`. Odoo's release-notes page did not answer that day, so the release day is not confirmed from Odoo.
  - **API: JSON-2,** called as `POST /json/2/<model>/<method>` with an API key as a bearer token. It is in the module `rpc`, which is LGPL-3 and installed automatically, so it is in Community with nothing to turn on.
  - **What can be called.** A call runs with the key's user's access rights. Only public methods can be called: none whose name starts with `_`, and none marked `@api.private`.
  - **The older XML-RPC and JSON-RPC** are deprecated, and the removal of their main services is planned for Odoo 22. This project uses JSON-2 only.
  - **The import's test mode can be called.** `base_import.import` holds the file in `file`, `file_name` and `file_type`. `parse_preview(options, count=10)` and `execute_import(fields, columns, options, dryrun=False)` are public. With `dryrun=True` it imports inside a savepoint that is rolled back, and returns the errors as `messages` with `type`, `message` and `record`. So G-3 holds.
  - **Not yet confirmed by a real call:** that the API user's rights allow this model. That is for the build.

  Sources:
  - https://raw.githubusercontent.com/odoo/odoo/20.0/odoo/release.py
  - https://raw.githubusercontent.com/odoo/odoo/20.0/addons/rpc/__manifest__.py
  - https://raw.githubusercontent.com/odoo/odoo/20.0/addons/rpc/controllers/json2.py
  - https://raw.githubusercontent.com/odoo/odoo/20.0/addons/base_import/models/base_import.py
  - https://www.odoo.com/documentation/20.0/developer/reference/external_api.html
  - https://www.odoo.com/documentation/20.0/developer/reference/external_rpc_api.html

  If a newer stable release appears before the spec is approved, this is checked again.
- **OQ-023** (raised 2026-12-09, resolved 2026-12-09) Does the licence of Odoo's public documentation allow indexing it and quoting passages with a citation (G-9)?
  Answer: yes. The repository github.com/odoo/documentation is under CC BY-SA 4.0 International, which allows copying and adapting with attribution, under the same licence. So:
  - an answer that quotes it links the page and names the licence;
  - any file of its text kept in this repository, such as an eval case holding a passage, is marked CC BY-SA 4.0, not MIT (D-040).

  Not checked: whether the licence file covers every page and image.
  Source: https://github.com/odoo/documentation/blob/master/LICENSE, checked by the project session on 2026-12-09.
- **OQ-020** (raised 2026-12-09, resolved 2026-12-09) How long does the audit log keep the values a write put into a record?
  Answer: the owner, 2026-12-09, in the coordinating session's chat: "Yes, approve it". That answered a question that named this recommendation: "written values kept only until the reset". The audit log keeps for 30 days what was done: the action, the model, the record, the fields changed, the approval decision and the time. The written values are kept only until the reset that removes them from Odoo.
- **OQ-019** (raised 2026-12-09, resolved 2026-12-09) Where do this project's backend, MCP server and chat app run? The backend and server could run on Railway under D-041, or on the stage 2 cluster beside Odoo. The chat app could run on Vercel, where D-002 puts user interfaces and D-075 puts `doc-intake`'s pages. This is this project's side of SQ-016. `doc-intake` answered its side with Railway. A Railway service sleeps, has a memory budget, and wakes on any outbound packet. The cluster can be offline (D-036). Answering a question needs Odoo either way.
  Note (2026-12-09): the project session's options. Either the backend runs on Railway, under D-041's memory budget (two services already take 500 MB); every Odoo call then crosses the tunnel, and Odoo must be reachable from the internet. Or it runs on the cluster beside Odoo, where Odoo is never published and the backend is offline only when Odoo is. Recommendation: the cluster for the backend and the MCP server, because the service is of no use without Odoo, and Odoo then stays private. The chat app runs on Vercel (D-002), as `doc-intake`'s pages do (D-075). The owner's to choose.
  Note (2026-12-09): `platform`'s stage 2 answer, relayed by the coordinating session. Nothing is built or agreed.
  - **Capacity: it fits.** Odoo can keep its worker processes. The limit that counts is `platform` R-069's 10 GiB of declared memory limits. With this project's high estimates the total comes to about 7,136 of 10,240 MiB: Odoo with 2 workers 1.5 GiB, Postgres with pgvector 1 GiB, this backend 0.5 GiB, the reset job about 0.5 GiB. Disk under 5 GB fits.
  - **The reset job.** This project's image, listed in `platform`'s cluster file and built after its tests, runs as a nightly CronJob through Argo CD. A run by hand or an early run is a Job named for its hour, so a second one in the same hour is refused by the cluster itself. The backend may get a role to create those Jobs in its own namespace only.
  - **Addresses.** The chat app on Vercel reaches the backend through the tunnel, at one public address under the domain. Odoo gets none. The backend:
    - handles CORS itself;
    - reads the visitor's address from `CF-Connecting-IP`;
    - offers `platform`'s health service a readiness address.
  - **Before the backend may run there:**
    - the owner's choice here also decides SQ-016;
    - `platform` needs a brief amendment (its non-goal "other projects' backends on the cluster"), a spec addition and a contract for a project's service on the cluster. Stage 2 would rather C-008 covered it than C-001.
  - **The coordinating session's two cautions:**
    - the cluster deploys whatever is on `main`, while the eval run comes after a merge. Whether the cluster waits for the eval result, as D-033 asks, has been asked of stage 2, and is not assumed;
    - C-013 lets only the site's origin read the health address from a browser. The chat app's origin would have to be added, which has been raised.
  Answer: the owner, in the `odoo-copilot` session's chat on 2026-12-09, after the project session's and the coordinating session's recommendations: "cluster for both i guess". The backend and the MCP server run on the stage 2 cluster beside Odoo. Only the backend gets a public address, and Odoo gets none. The chat app runs on Vercel. This answers this project's side of SQ-016, which the coordinating session records in `shared/` at the owner's word.
  The coordinating session's four conditions become requirements: a deploy waits for the eval run, the service is isolated on the home server, production keys are sealed, and building the production indexes has a stated maximum (SPEC.md R-122 to R-126).
  Holds once `platform` allows a project's service on the cluster, and the home server has the memory (OQ-034).
- **OQ-021** (raised 2026-12-09, resolved 2026-12-09) Where are the audit log and the retrieval index of G-9 stored? Either in Postgres that `platform` provides through C-011 (Neon, D-054), or in the Postgres beside Odoo on the cluster. The index needs vector search (D-028). If it is C-011, this project becomes a consumer of that contract.
  Note (2026-12-09): the project session's estimate. The structure index for the modules in scope (3,000 to 5,000 fields) and their documentation (2,000 to 5,000 passages) at about 4 KB a vector come to 20 to 40 MB; the audit log for 30 days to a few MB. Options: Neon through C-011, or a database in the cluster's Postgres with pgvector, outside any backup. Recommendation: the cluster's Postgres if OQ-019 goes to the cluster, otherwise Neon. The owner's to choose.
  Answer: the owner, in the same message as OQ-019: "cluster for both i guess". The audit log and the indexes live in their own database of the cluster's Postgres, with pgvector. There is no backup, so the audit log is lost if the cluster is rebuilt, and the public page says so (SPEC.md R-056, R-123). Neon was not chosen, because an audit entry on every action would keep the database awake and spend the free hours `ask-boris` depends on.
- **OQ-026** (raised 2026-12-09, resolved 2026-12-09) What does C-007 carry for `doc-intake`? Its brief asks for one draft vendor bill with lines, for a vendor that already exists (doc-intake OQ-004, OQ-020). And are the reviewer's acceptance there and this project's approval one step or two (doc-intake OQ-017; ARCHITECTURE.md, "A write into Odoo")?
  Note (2026-12-09): the project session sent the coordinating session, for `doc-intake`, a first outline:
  - **Caller and tool:** one write tool, for example `create_draft_vendor_bill`, called by `doc-intake`'s backend as an MCP client.
  - **Database:** `doc-intake`'s own database, chosen by caller and never by the request text.
  - **Request:** an idempotency key (the review item), an existing vendor by exact reference, the bill reference, dates, the currency, and lines whose taxes refer to existing taxes.
  - **Result:** a draft bill's id and link, or refusal codes; the audit-log entry either way.
  - **Never:** confirming, posting or paying it; creating vendors, products or taxes.

  Still open: the approval step, and how the call authenticates.
  Note (2026-12-09): `doc-intake`'s answer, relayed by the coordinating session. Nothing is agreed and C-007 stays Proposed.
  - **What the outline covers:** the core of `doc-intake`'s G-3 and OQ-004.
  - **What it adds:**
    1. **Lookups before the write.** Read tools for vendors, purchase taxes and active currencies in its database, so a reviewer sees "vendor not found" before accepting. Natural keys on the write tool would be the alternative.
    2. **The same invoice accepted many times.** Many visitors accept the same demo invoice. Odoo's duplicate check on vendor and bill reference must not refuse a draft, and the idempotency key is the review item, not the document.
    3. **Retries.** A retry with the same key and content returns the first result; a refusal only for the same key with different content.
    4. **Totals.** The document's stated totals go in, Odoo's computed totals come out, and the contract says whether prices include tax.
    5. **The bill's values in the result,** since Odoo is not published and a link is of no use to a visitor.
    6. **Who accepted.** A role and the review item, never a network address (D-047).
    7. **A source document id** on the bill; attaching the PDF is optional.
    8. **Reachability.** A cheap "is Odoo reachable" call, or C-013.
    9. **No model on this path.** It asks that confirmed.
    10. **A fake server** that satisfies the contract, for its build and CI.
  - **Not needed:** a tool for a missing vendor, or any update after review.
  - **Approval,** `doc-intake`'s session's view and not the owner's decision: one step for the person. This server refuses a call without the acceptance, limits `doc-intake`'s key to this one tool in its own database, and logs it.
  - **Reach:** `doc-intake` on Railway calls this server over HTTPS through the tunnel, with a service key held as a Railway secret. Odoo stays unpublished.

  The project session's view, for the spec:
  - point 9 is right: the C-007 tools run no model, so they cost nothing under D-047 and D-048;
  - point 10 belongs to step 2 of the order of delivery;
  - point 2 means `doc-intake`'s drafts count toward the early reset only in `doc-intake`'s own database (OQ-025);
  - one step or two stays the owner's choice.
  Note (2026-12-09): `doc-intake` checked SPEC.md R-080 to R-089. What changed in the draft as a result:
  - R-083 states how long a key is remembered;
  - the fake of R-089 also answers lookups, refusals and status;
  - R-053 uses `doc-intake`'s own reset period for its writes;
  - R-127 is for the chat app only;
  - added: R-091 (refusals), R-092 (its database's seed, from a data file it supplies), R-093 (the same ids after a reset), R-094 (a status call), R-095 (the next reset) and R-096 (a 30-second time limit).

  On approval, two views stand for the owner:
  - **`doc-intake`'s:** one step for the person. This server still enforces it (R-086 to R-088), and the accept button may carry wording C-007 fixes. Two screens is its last choice.
  - **This project's:** the same, provided the acceptance is logged as the approval (R-050).

  `doc-intake`'s agreement stays informal until its own spec exists, so C-007 stays Proposed (D-069).
  Answer: what C-007 carries is in SPEC.md R-080 to R-096, from `doc-intake`'s two answers. On approval, the owner answered in this chat on 2026-12-09: "One step". The question put was whether `doc-intake`'s reviewer's acceptance counts as the approval to create the draft bill, with this server still refusing a request without it, limiting `doc-intake`'s key to that tool, and logging the acceptance as the approval; or whether a second approval screen is shown. `doc-intake`'s OQ-017 is the same question on its side, for the coordinating session to route.
- **OQ-028** (raised 2026-12-09, resolved 2026-12-09) Which parts of this project are written in Go and which in Python? D-001 says Go for services outside the AI layer. D-053 makes platform's model library Python only. Odoo itself is Python. For the design.
  Note (2026-12-09): docs/design.md proposes one Python service for the agent and the MCP server, and Python for the reset job (ADR-0001, Proposed). The chat app is TypeScript. It is answered when the design is approved.
  Answer: one Python service for the agent and the MCP server, Python for the reset job and the generator, TypeScript for the chat app (ADR-0001). D-001 is read as not applying, because the service is in the AI layer. The owner approved this with the design: "approve the design", 2026-12-09.
- **OQ-030** (raised 2026-12-09 in the coordinating session's review, resolved 2026-12-09) Can platform's gate start an Odoo and its Postgres for this project's eval job? It would have to fit within the job's time and the eval run's limits (D-061). Step 1 of the order of delivery runs the eval set against an Odoo started inside the CI job. The gate's workflow is `platform`'s (D-055), and today it starts no service for a project; C-001 and C-005 say nothing about one. A request to `platform` at spec time, as OQ-027 is to `evals`.
  Answer: `platform`'s answer, relayed by the coordinating session on 2026-12-09. Nothing is built or agreed yet.
  - **How it fits.** It fits the gate as built, with no change to C-001, if this project's own `prepare` or eval command starts Odoo and Postgres itself. It runs them with `docker run` on the runner, waits for Odoo's health address, loads the seed, runs the cases and stops them. The gate need not know. `platform`'s `test-database.sh` does the same for a throwaway Postgres.
  - **No `services:` in the workflow.** `platform` keeps GitHub Actions `services:` out of the gate's workflow: they would apply to every project's job, and would put a third-party image into the workflow that runs with every project's keys.
  - **How the job runs.**
    - Only on a push to `main`, one job per touched project, one run per project at a time.
    - On `ubuntu-latest`, which has 16 GB of memory and Docker.
    - In the environment `development`, whose keys are in the eval step only.
  - **Time.** The eval step's limit is 28 minutes, the job's 40. The harness's 25 minutes count from the command's start (evals R-023), so a cold start of 5 to 13 minutes, plus pulling images, comes out of those 25.
  - **Caching.** A project's command has none today. The smallest change would be an optional C-001 field (`eval_cache`). That takes an ADR, the owner's acceptance in `platform`'s chat, and the agreement of every C-001 consumer. `platform` proposes it only once a measured cold start does not fit.
  - **Conditions,** because job logs are public and the step holds development keys. These become requirements of the eval set in the spec, each citing this answer:
    - no key passes into the containers: only values made in the job, or `trust` authentication on localhost;
    - throwaway values are masked with `::add-mask::` before first use, and container logs reach the job log only after masking;
    - images are pinned by digest, never by tag;
    - nothing listens beyond the runner, and there is no tunnel;
    - Odoo's Postgres is its own throwaway one, never the development Neon database;
    - the seed and any cache hold only synthetic data and no key;
    - a trap in the command cleans up, so a run that is cut off leaves nothing.
  - **Not yet measured:**
    - whether an official `odoo` image for 20 is published;
    - the real cold start on a hosted runner, which is the first thing to measure once the design allows code, and which decides whether the cache field is needed;
    - whether about 1 GB holds with the seed.
  - Every merge that touches this folder adds this run to the gate.

## Proposed changes to shared/

- **P-001** (2026-12-09) File: DECISIONS.md
  Change: add to D-049 how it applies to `odoo-copilot`.
  - **Questions and answers.** A visitor's question and the agent's answer are never stored in production. Nor is the visitor's network address.
  - **Uploaded files.** An uploaded import file is held only for the visit and never stored.
  - **Records written.** What a visitor causes to be written into `odoo-copilot`'s Odoo database (records created or edited, imported rows) is kept there until the next reset.
  - **The audit log** keeps for 30 days what was done: the action, the model, the record, the fields changed, the approval decision and the time. The written values are kept only until the reset (OQ-020).
  - **What other visitors see.** The public page of recent actions never shows written values. What limits a visitor's writes follows OQ-029.

  Reason: the agent writes into Odoo what a visitor asks it to, and other visitors read the same database. The owner chose an audit log that outlives the reset (OQ-006). D-049 as worded forbids storing any prompt or answer text in production, and its amendment of 2026-12-08 covers only `doc-intake`, where no visitor uploads anything. The owner answered OQ-020 and the first part of OQ-029 on 2026-12-09. The limits on a visitor's writes, the rest of OQ-029, follow in the spec.
  Status: Applied 2026-12-09
- **P-002** (2026-12-09) File: DECISIONS.md, and CONTRACTS.md when the site specifies its slice for demos
  Change: record that `odoo-copilot` owns its chat UI as its own app, and that the site links to it and shows its eval page, as D-075 records for `doc-intake`. Where the app is hosted is left to this project's OQ-019. Showing the demo as offline when the cluster cannot be reached follows D-036. C-013, the health address the site checks, is Proposed and not yet defined. How the app itself says so is this project's OQ-031.
  Reason: OQ-007. The root CLAUDE.md says the site hosts each project's demo; ARCHITECTURE.md already says the site links to the chat UI.
  Status: Applied 2026-12-09
- **P-003** (2026-12-09) File: CONTRACTS.md (C-008)
  Change: note in C-008's entry what the demo definition will hold, so `platform`'s stage 2 design can plan the Odoo demo:
  - the newest stable Community release (OQ-003, OQ-018);
  - Odoo's sample data plus a generated fictional business;
  - a database per project (D-004);
  - a reset to the seeded copy every night, early after many changes, at most once an hour, and by hand (OQ-008).

  The file itself comes with this project's spec, and the entry stays Proposed.
  Reason: platform's stage 2 design reserves room for Odoo and its Postgres and waits on C-008 for the rest. The reset job's shape decides what runs on the cluster.
  Note (2026-12-09): `platform`'s stage 2 answer lists what C-008 must state for its task T-54:
  - Odoo's image, by fixed version or digest;
  - the Postgres image and version, and pgvector's version;
  - Odoo's settings: workers, memory limits per worker, `list_db=False`, `proxy_mode`, `db_filter`, and no calls to odoo.com;
  - the names of the databases and templates;
  - for the reset job: the image's sources, Dockerfile, test, command, schedule in UTC, time limit and memory;
  - memory and disk for every container and volume;
  - the name and purpose of every key;
  - each demo's readiness name and address;
  - the public addresses, the backend's only;
  - the ports;
  - confirmation that the data may be lost without a backup.

  These go into C-008's file with this project's spec.
  Status: Applied 2026-12-09
- **P-004** (2026-12-09) File: ARCHITECTURE.md
  Change: in "A write into Odoo", say that in the public demo the approver is the visitor (OQ-005). Say that the audit log entry is kept for 30 days across resets (OQ-006). Under "How they connect", say that this project offers no public MCP endpoint in this version (OQ-008).
  Reason: the diagram leaves the approver unnamed. Whether `doc-intake`'s reviewer and this approval are one step stays open (OQ-026).
  Status: Applied 2026-12-09
- **P-005** (2026-12-09) File: ARCHITECTURE.md
  Change: in "A write into Odoo", replace "Whether the reviewer and the approver are the same person or the same step is an open question" with: for `doc-intake`, the reviewer's acceptance is the approval. There is one step for the person. `odoo-copilot` refuses a request without it and records it in the audit log as the approval. The diagram's "Ask approval for the write" and "Approve" steps then fall away for `doc-intake`'s path.
  Reason: the owner's answer to OQ-026, "One step", 2026-12-09.
  Status: Applied 2026-12-09
- **P-006** (2026-12-09) File: CONTRACTS.md
  Change: give C-007 and C-008 their schema locations, `odoo-copilot/contracts/c-007-draft-record-creation.md` and `odoo-copilot/contracts/c-008-odoo-demo-definition.md`, both at version 0.1 and still Proposed. They come in two pull requests, one for each contract. C-007 becomes Active when `doc-intake`'s approved spec refers to it, and C-008 when `platform`'s does (D-069). Note under C-008 that `odoo-copilot`'s own services are described elsewhere, by a `cluster` target in C-001 if that is settled (platform OQ-090).
  Reason: the owner's word, "start the C-007 and C-008 contract files", 2026-12-09. SPEC.md's Interfaces table says the files come with the spec's approval.
  Status: Applied 2026-12-09, by the coordinating session (workspace pull request 333), with both contracts at version 0.3

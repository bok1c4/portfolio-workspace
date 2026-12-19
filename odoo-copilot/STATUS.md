# Status: odoo-copilot

- Last updated: 2026-12-19
- Phase: Build, step 2 (T-10 and T-11), then step 3 (T-12, the import assistant)

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-09 |
| Spec | Approved 2026-12-09 |
| Design document | Approved 2026-12-09 (docs/design.md, ADR-0001 to ADR-0005) |
| Code | T-01 to T-05 and T-07 to T-09 merged (pull requests 335, 348, 350, 351, 358, 372, 375, 379, 380, 383). T-06 waits on `evals`' S-24. T-10 in pull request 386. T-11 and T-12 next, started at the owner's word on 2026-12-19 ("Start the session") |
| Eval set and published result | None |
| Live deployment | None |

## Now

The owner let this project into the build phase on 2026-12-09, in the
coordinating session's chat ("Yes, merge all three, and odoo-copilot may
enter build"). D-022 records it. Building follows `docs/design.md` task by
task, tests first, each task in its own pull request.

- **T-01** adds the package `odoo_copilot` with its configuration (R-042),
  `platform.yaml` with the target `none` (C-001 has no cluster target yet,
  platform OQ-090), the test command, the fake JSON-2 server, and the
  search that proves R-113.

- **T-02** (pull request 348, merged) adds the JSON-2 client
  `odoo_copilot.odoo`. It has a 20-second timeout, follows no redirect, and
  its errors carry only a code; its docstring lists each code and where it is
  defined. It also adds `odoo_copilot.marker`, which finds the reset marker
  by its external id `__odoo_copilot__.reset_marker` (ADR-0005), and the live
  probes in `tests/integration/test_odoo20.py`.

- **T-03, part 1** (pull request 350, merged): `tests/integration/test_r114_roles.sh`,
  written by Codex at the owner's request, with Postgres pinned by digest.
  On a throwaway Postgres 16 and Odoo 20.0 it shows the R-114 checks
  the design gave T-03:
  - Odoo 20.0 serves a database its role does not own;
  - the reset role is refused (42501) when it alters or updates
    `res_partner`;
  - the reset role can force-drop its own database;
  - the reset role is refused (42501) for `INSERT`, `DELETE`, `TRUNCATE` and
    `DROP TABLE` too, and is neither a member of `odoo` nor a superuser
    (ADR-0004, C-008).

  The roles are shown on plain Postgres 16, without pgvector. C-008 leaves
  the Postgres major version and pgvector's version open (its point (b)).
  The check runs again on C-008's image once (b) is settled. This run is
  evidence that Odoo 20.0 works on Postgres 16, not the decision. Once T-06's
  `images.lock` exists, the script reads the Odoo digest from it, so the
  script and C-008 cannot drift (R-133).

  It passed on 2026-12-09, run by the project session, with Odoo
  `sha256:e5237d11009d07400a451d4365ace39a6a3dec78d97a4d6ba10fa94ade893548`
  and Postgres
  `sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d`.
  This is one-time evidence: the gate does not run it yet (OQ-039, raised
  with T-02). The seed generator and the reset command are T-03's next
  part.

- **T-03, part 2** adds `odoo_copilot.seed`:
  - `plan`: the business for a reset day, as data. One fixed random seed
    (R-060); dates as offsets from the reset day (R-061); invented names
    (R-062); twelve months of customers, suppliers, products, quotations,
    sales and purchase orders, invoices (some overdue) and stock moves
    (R-063); fixed external ids (R-093). It is tested without Odoo.
  - `intake`: `doc-intake`'s data file, checked against C008-9a, each key
    becoming an external id (R-092, R-093). The file does not exist yet.
  - `reset.restore`: steps 1 and 2 of the reset under an advisory lock,
    tested on a throwaway Postgres in the gate's tests job. This runs
    `scripts/test.sh` under `platform`'s `test-database.sh` (R-114, S-4).
  - `requirements.lock`: psycopg and PyYAML, hash-checked.

  **T-03's last part** (its own pull request) adds:
  - `seed.write`: the plan and `doc-intake`'s file written into Odoo through
    JSON-2 as the seed user, by `load` and Odoo's own workflow methods;
  - `seed.command`, the entry point `python -m odoo_copilot.seed reset
    --database oc_demo|di_demo|--all`: the lock over the whole run, the hourly
    guard, the restore, a wait until Odoo serves the new database, the seed,
    and a new marker carrying the reset's UTC hour;
  - `tests/integration/test_reset_odoo20.py`, opt-in with
    `ODOO_COPILOT_ODOO20=1`.

  The integration test builds a throwaway Odoo 20.0 with C-008's modules and
  sample data, and makes its seed user and key inside it (OQ-039). It passed
  on 2026-12-09 in 4 minutes 54 seconds, run by the project session: 6
  passed, 1 expected failure. The images were Odoo
  `sha256:e5237d11009d07400a451d4365ace39a6a3dec78d97a4d6ba10fa94ade893548`
  and Postgres
  `sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d`.
  It shows:
  - a year of business written (R-063, R-064);
  - the same records and ids from the same day (R-060, R-093);
  - the same invoices overdue by the same days a month later (R-061);
  - `doc-intake`'s vendors, taxes and currencies present, with the same ids
    after a second reset (R-092, R-093);
  - the reset role owning the databases and Odoo's role the tables (R-114).

  The owner approved both changes it found ("Yes to all three"):
  - **OQ-040:** the marker is found through `res.partner`'s
    `get_external_id`, since Odoo 20.0 closes `ir.model.data` to non-system
    users. ADR-0005 is amended.
  - **OQ-041:** the seed user also gets "Products / Create". C-008 is at
    version 0.4.

  With them, the test's last run passed all 9 tests in 4 minutes 33
  seconds, the hourly guard (R-066) included. It also ran T-02's two
  pending probes (below).

**T-02's two probes that need keys have now run,** in T-03's integration
test on a throwaway Odoo 20.0 with throwaway keys (OQ-039):
- a least-rights user reads the marker, through the amended lookup
  (OQ-040);
- an expired key is refused while a live one works.

OQ-038 holds the evidence on a key's life. `tests/integration/test_odoo20.py`
stays for a company's own disposable Odoo.

### T-02 live probes: one-time evidence until CI runs them

The probes are skipped unless their variables are set, so the gate's tests
job does not run them. Until a task wires them into CI (OQ-039), a result
from them is one-time evidence, recorded here with the image's digest.

- **Process health (R-042):** passed, as reported by the Codex run on
  2026-12-09. It ran with `ODOO_T02_HEALTH_URL` set to a disposable Odoo
  20.0 and needed no key. `/web/version` and `/web/health` answered on
  `20.0-20261203`, linux/amd64 image digest
  `sha256:e5237d11009d07400a451d4365ace39a6a3dec78d97a4d6ba10fa94ade893548`,
  with a disposable PostgreSQL 16 holding only Odoo's base schema.
- **The marker and least rights (R-114):** pending. This probe needs:
  - a disposable Odoo 20.0 database with synthetic data;
  - the archived marker contact, with `ref` set to `resetting` and the
    external id `__odoo_copilot__.reset_marker`;
  - a least-rights backend user and its key, provisioned by the owner.

  It runs with `ODOO_T02_LIVE=1`, `ODOO_URL`, `ODOO_DATABASE_OC` and
  `ODOO_API_KEY_OC`. It finds the marker as the backend does, through
  `ir.model.data`, and needs no numeric id. If the least-rights user cannot
  read `ir.model.data`, the owner gets the amendment to ADR-0005 first.
- **An expired key (OQ-038):** pending. Besides the variables above, it
  needs `ODOO_T02_EXPIRED_KEY`: a second key of the same user, known to have
  worked before its recorded expiry. The owner provisions both keys; no
  session makes or handles a key.

## Next

- **T-10** (2026-12-10), C-007's tools and their fake, is in pull request
  386, brought up to date with `main` on 2026-12-19. Started at the owner's
  word ("Start T-10"). What is left for T-11: serving the tools and the fake
  over `/mcp`, with the fake's start command (C-007's pending point (b));
  the C-007 key reaching only these tools (R-087); and the audit recorder
  and `observe` passed in. The early reset in `intake_status` comes with
  T-14.
- **T-11** (2026-12-19), `/mcp`, `keys` and `mcpserver`, is in its pull
  request, on top of T-10's. It serves the read tools to any MCP client with
  a known key (R-040), the proposal tools only when write tools are turned
  on, with an MCP elicitation before the write (R-041, ADR-0002), and
  C-007's five tools to `doc-intake`'s key only (R-087). A call without a
  known key is refused before any tool runs (R-044). C-007's fake now has a
  start command (OQ-044). MCP sessions are kept in memory, since the SDK
  elicits only within a session (OQ-045). Left for later: the backend's own
  start program, `/ready` and telemetry (T-15); the chat API and its
  approval route (T-13, or T-12 for the import); `docs_search` over MCP,
  once the docs index is built (T-15).
- **T-12** follows, in its own pull request, at the owner's
  word on 2026-12-19 ("Start the session"). The import assistant
  (G-3), is the owner's priority: it is to be shown on the portfolio site as
  a recorded run on a synthetic file only.
- **T-04, T-05, T-07, T-08 and T-09** are merged (pull requests 372, 375,
  379, 380, 383). OQ-043 was approved by the owner: the structure index
  reads `fields_get` over 25 models, since Odoo 20.0 closes `ir.model` to
  the backend's users. Retrieval and the model call come into the agent as
  functions, joined in T-11; the approval routes, reading the marker every
  60 seconds, the daily clean-up and `observe` are wired in T-11. Fetching
  the documentation checkout and calling the index build belong to T-06 and
  T-15.
- C-008 version 0.4 remains Proposed until `platform`'s approved spec refers
  to it; the coordinating session registers version 0.4.
- **The real-Odoo tests in CI:** the throwaway-Odoo test takes about 5
  minutes. Whether it joins the gate's tests job is settled with T-06
  (OQ-039).
- **The marker's name,** `__odoo_copilot__.reset_marker`, is fixed in
  `odoo_copilot/marker.py`. ADR-0005 gives only that its external id is
  fixed. T-03's seed generator and the templates import it from there. The
  design's next amendment states the name.
- **T-06** waits for `evals`' S-24, approved by the owner, and for the
  install step that pulls this project's images.
- **C-007** is Active since 2026-12-09, at version 1.0 (the text of 0.3):
  `doc-intake`'s approved spec refers to it (D-069; register, PR 359).
- **C-008** is in `contracts/` and Proposed. It becomes Active when
  `platform`'s approved spec refers to it (D-069).
- **Other projects' approvals the spec depends on:**
  - `evals`' S-24 (OQ-027);
  - `platform`'s cluster contract, OQ-088 and OQ-090 (R-124, task T-15).
    The gate's time limits are met (`platform` pull request 329);
  - C-013's origin;
  - the home server's memory (OQ-034);
  - an embedding cache (OQ-035).

## Blocked on

- **T-06, the eval set:** `evals`' S-24.
- **T-15 and the live demo:** `platform`'s stage 2 work (OQ-088, OQ-090),
  the stage 2 cluster, set up from 2026-12-09 (D-024), and C-008.
- **Within the build:** no key is made by a session, nothing is deployed,
  and nothing runs on the home server. Model calls in development go only
  through `platform`'s library.

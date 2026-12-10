# Status: odoo-copilot

- Last updated: 2026-12-09
- Phase: Build, step 1

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-09 |
| Spec | Approved 2026-12-09 |
| Design document | Approved 2026-12-09 (docs/design.md, ADR-0001 to ADR-0005) |
| Code | T-01 merged (pull request 335). T-02 merged (pull request 348); its two probes that need keys are pending. T-03 part 1, the role checks, merged (pull request 350). T-03 part 2, the generator's plan and the restore, in its pull request |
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

  **T-03's last part** writes the plan into Odoo through JSON-2 as the seed
  user, sets the marker, adds the hourly guard and the
  `reset --database …|--all` entry point, and runs a reset on a real Odoo
  20.0. That needs the seed user's key on a disposable Odoo: either the
  owner provisions it, or the owner allows throwaway keys made inside a
  throwaway Odoo (OQ-039).

**T-02 is not finished until both probes that need keys have run on a real
Odoo 20.0:** the marker read by the least-rights user, and the expired key
with OQ-038's evidence on a key's lifetime. They need a disposable Odoo with
keys the owner makes. If the least-rights user cannot read `ir.model.data`,
the ADR-0005 amendment goes to the owner before any workaround.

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

- **T-04** (2026-12-10), retrieval, is in its pull request. OQ-043 was
  approved by the owner: the structure index reads `fields_get` over 25
  models, since Odoo 20.0 closes `ir.model` to the backend's users. Fetching
  the documentation checkout and calling the build belong to T-06 and T-15.

- **T-03's last part, then T-04 and T-05,** each in its own pull request.
  T-03 ends with writing the plan into a real Odoo 20.0 and the reset
  command's entry point.
  C-008 version 0.3 remains Proposed until `platform`'s approved spec refers
  to it.
- **Checks still to run on a real Odoo 20.0:**
  - an API key's life (OQ-038);
  - the least-rights user reading the marker contact.

  Both need keys the owner makes on a disposable Odoo. Odoo running on a
  database its role does not own, and the reset role unable to change a
  table, are shown by T-03 part 1, on Postgres 16 without pgvector.

  If one fails, the owner gets the amendment before anything works around
  it.
- **The marker's name,** `__odoo_copilot__.reset_marker`, is fixed in
  `odoo_copilot/marker.py`. ADR-0005 gives only that its external id is
  fixed. T-03's seed generator and the templates import it from there. The
  design's next amendment states the name.
- **T-06** waits for `evals`' S-24, approved by the owner, and for the
  install step that pulls this project's images.
- **C-007 (version 0.3) and C-008 (version 0.3)** are in `contracts/`,
  located in the shared register, and Proposed. Each becomes Active when its
  consumer's approved spec refers to it: `doc-intake`'s for C-007,
  `platform`'s for C-008 (D-069).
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

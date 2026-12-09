# Status: odoo-copilot

- Last updated: 2026-12-09
- Phase: Build, step 1

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-09 |
| Spec | Approved 2026-12-09 |
| Design document | Approved 2026-12-09 (docs/design.md, ADR-0001 to ADR-0005) |
| Code | Task T-01 written (package skeleton, `platform.yaml`, test command, fake JSON-2 server), in its pull request |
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

- **T-03, part 1** (pull request in review): `tests/integration/test_r114_roles.sh`,
  written by Codex at the owner's request, with Postgres pinned by digest.
  On a throwaway Postgres 16 and Odoo 20.0 it shows the three R-114 checks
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

## Next

- **T-02 to T-05,** each in its own pull request. T-02 and T-03 carry the
  checks the design promised on a real Odoo 20.0:
  - an API key's life (OQ-038);
  - the least-rights user reading the marker contact;
  - `/web/health`;
  - Odoo running on a database its role does not own;
  - the reset role unable to change a table.

  If one fails, the owner gets the amendment before anything works around
  it.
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

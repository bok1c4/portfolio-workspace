# C-008: Odoo demo definition

What `platform` runs on the stage 2 cluster for the Odoo demo: the Odoo
instance, its Postgres, the two project databases, how they are seeded and
reset, and the limits, keys and addresses that come with them.

- Contract: C-008, "Odoo demo definition: version, modules, seed data and
  reset job to run" (../../shared/CONTRACTS.md)
- Version: 0.4
- Status in the register: **Proposed**. Written by `odoo-copilot` at the
  owner's word on 2026-12-09 ("start the C-007 and C-008 contract files").
  - **What it rests on:** R-060 to R-069, R-101, R-114, R-120 to R-123 and
    R-133 of ../SPEC.md, approved on 2026-12-09. It answers what
    `platform`'s stage 2 session listed for its task T-54 (platform OQ-088
    and OQ-090; ../OPEN_QUESTIONS.md, P-003).
  - **When it becomes Active:** when `platform`'s approved spec refers to
    it (D-069). Its R-077 to R-079 already depend on it.
- Amended: 2026-12-09, version 0.4, approved by the owner ("Yes to all
  three"; OQ-041). The seed user also gets "Products / Create"
  (`product.group_product_manager`). On Odoo 20.0 the four manager groups
  cannot create a product, so the generator needs it. Only the seed user
  gets it; the backend's least-rights users do not. Found on a throwaway
  Odoo 20.0 with throwaway keys (OQ-039).
- Amended: 2026-12-09, version 0.3, after the coordinating session's review:
  - the admission policy admits a fixed set of reset commands;
  - the reset role drops and creates only the two project databases;
  - the setup Job builds the templates, with the API users and their keys'
    hashes;
  - a seed user and its key;
  - the marker contact.
- Amended: 2026-12-09, version 0.2, after `platform` stage 2's check of
  version 0.1:
  - two namespaces, and the backend's narrow right to create reset Jobs;
  - Odoo's readiness at process level only;
  - pinning by digest for others' images and by tree tag for this
    repository's;
  - disk sizes as declarations;
  - the CronJob's settings, and the one-reset-an-hour guard;
  - where the superuser password lives;
  - the tax rounding method, decimal places, and `doc-intake`'s data file.
- A value nobody has fixed yet says **pending**, with the question that
  holds it. A value that rests on an estimate says **estimate**.

## Purpose

`odoo-copilot` owns the definition of the Odoo demo; `platform` runs it
(D-015). This file is that definition, in the terms `platform` needs to run
it from `main` by GitOps (platform R-064, R-077).

## Provider and consumers

- **Provider:** `odoo-copilot`, which defines the demo.
- **Consumer:** `platform`, which runs it.
- **Uses it without being a party:** `doc-intake` uses its own database
  only through `odoo-copilot` (C-007). Its seed data comes from a file it
  supplies (C008-9).

## Out of scope

- `odoo-copilot`'s backend and MCP server, and its index-build job. They
  are this project's services on the cluster. `platform` recommends that
  they be described through a `cluster` target in C-001 (platform OQ-090).
  Until that is settled, what they need is listed in "Appendix: this
  project's services" and is not part of this contract's rules.
- How Odoo, the seed generator and the reset job are built inside. That is
  `odoo-copilot`'s design.
- Backups. There are none (C008-17; platform R-079).

## Words used here

- **Instance:** the one Odoo server process and its Postgres.
- **Project database:** `oc_demo` for `odoo-copilot`, `di_demo` for
  `doc-intake` (C008-6).
- **Template:** a database holding the installed modules and Odoo's own
  sample data, from which a project database is restored.
- **Generator:** `odoo-copilot`'s program that adds the fictional business
  for a reset day (R-060 to R-063).
- **Reset:** restoring a project database from its template, then running
  the generator for the day.

## Rules

### What runs

- **C008-0 Namespaces.**
  - **`odoo`:** Odoo, its Postgres, the reset CronJob, the reset Jobs and a
    one-time setup Job.
  - **`odoo-copilot`:** this project's backend and index-build job
    (appendix).
  - **The backend's only right in `odoo`:** `get` on the reset CronJob, by
    its name, and `create` on Jobs. No right on secrets or on anything else.
    A ValidatingAdmissionPolicy, written and tested by `platform`, admits a
    Job created by the backend's service account only if it is named
    `^reset-[0-9]{10}$` and carries exactly the CronJob's image, service
    account and volumes, with its container's `args` from this fixed set.
    The CronJob uses the same field, `args`, for `reset --all`:
    - `reset --database oc_demo`;
    - `reset --database di_demo`;
    - `reset --all`.

    So an early reset of one database leaves the other alone (R-069), and a
    compromised backend cannot start a pod of its own choosing, or read
    `odoo`'s keys.
  - **The one-time setup Job** in `odoo` builds the templates and the
    roles. It is in the declared state only until the templates exist, and
    is added again for a rebuild. While it is declared, it is counted:
    `platform` puts the sum with it at 7,648 of 8,192 MiB. It is started by the owner, never by the backend.
- **C008-1 Odoo.** Odoo 20.0 Community.
  - **Pinning:** an image from another party is named by digest. An image
    built from this repository is named by the tree tag of its sources
    (`platform` R-076), as the cluster's check requires (R-133, as amended
    by S-2, approved by the owner on 2026-12-09).
  - Whether the official `odoo` image publishes a 20.0 build is
    **pending** (a). If not, `odoo-copilot` builds its own from Odoo's
    published 20.0 sources, listed in `platform`'s images like `health`.
- **C008-2 Postgres.** A Postgres major version that Odoo 20.0 supports,
  with the `pgvector` extension, as one image from another party, named by
  digest. The major
  version and pgvector's version are **pending** (b). The same Postgres
  holds the two project databases, their templates, and `odoo-copilot`'s
  own database `oc_app` (C008-6).
- **C008-3 Odoo's settings.**

  | Setting | Value | Why |
  | --- | --- | --- |
  | `workers` | `0`, one threaded process | Memory is short (R-101; OQ-034) |
  | `limit_memory_soft`, `limit_memory_hard` | not used with `workers = 0`; the container's limit bounds it (C008-12) | |
  | `list_db` | `False` | The database manager is never reachable (platform R-079) |
  | `dbfilter` | `^(oc_demo\|di_demo)$` | Only the two project databases are served |
  | `proxy_mode` | `False` | Odoo is never behind a public proxy: only the backend reaches it (R-120) |
  | Outbound calls to odoo.com | none | No call to Odoo S.A.'s servers. How, for example by leaving out the module that makes such calls, is `odoo-copilot`'s design |
  | `admin_passwd` | a sealed key (C008-14) | |

- **C008-4 Modules.** Installed in both templates:
  - contacts, sales, purchase, inventory and invoicing;
  - `base_import`;
  - the module that provides the JSON-2 API, `rpc`, which installs itself.

  Nothing from Enterprise, and no custom module (the brief's non-goals).
- **C008-5 Odoo's sample data.** Loaded into both templates when the
  modules are installed (OQ-003, OQ-008).

### Databases

- **C008-6 Names.**

  | Database | Holds | Used by |
  | --- | --- | --- |
  | `oc_demo` | The odoo-copilot demo business | Odoo, for `odoo-copilot` |
  | `oc_demo_template` | Modules and sample data, no generated business | The reset job |
  | `di_demo` | `doc-intake`'s vendors, taxes and currencies, and its draft bills | Odoo, for `doc-intake` through C-007 |
  | `di_demo_template` | Modules and sample data | The reset job |
  | `oc_app` | `odoo-copilot`'s audit log and indexes, not an Odoo database | `odoo-copilot`'s backend and index-build job |

- **C008-7 Kept apart.** A record in one project database is never seen
  from the other (D-004; platform R-078). Odoo's `dbfilter` and the
  backend's per-key choice of database (C-007, C007-4) keep them apart.
- **C008-8 Roles.**
  - **Odoo's own role** owns the templates, and every table and the `public`
    schema inside them and inside `oc_demo` and `di_demo`. The setup Job
    sets the `public` schema's owner to Odoo's role explicitly, so a copy
    does not hand it to the database's owner.
  - **The reset job's role** has `CREATEDB` and the right to end other roles'
    connections (`pg_signal_backend`). It has no membership in Odoo's role.
    - It owns `oc_demo` and `di_demo` themselves. Owning a database gives no
      right on the tables inside it, which keep Odoo's role as their owner
      when copied from a template.
    - After creating each, it grants Odoo's role `CONNECT`, `CREATE` and
      `TEMPORARY` on it.
    - The templates are marked as templates (`datistemplate`), so a role
      that does not own them may copy them.
    - So it can drop and create the two project databases, and cannot
      change a table in an Odoo database (R-114, as amended by S-4).
    - Whether Odoo 20.0 runs normally on a database its role does not own
      is proven in the design's integration test (T-03). If it does not,
      the owner is brought a reworded acceptance for R-114.
  - **The setup Job** builds the templates once, and again after a rebuild,
    as Postgres' superuser in `odoo`.
  - **`oc_app`'s writer role** may connect to `oc_app` only, never to an
    Odoo database (R-114, R-123).

### Seed and reset

- **C008-9 Seed.**
  - **`oc_demo`:** the template, plus the generator's business for the reset
    day (R-060 to R-063).
  - **`di_demo`:** the template, plus the vendors with VAT numbers, the
    purchase taxes (not included in price) and the active currencies listed
    in `doc-intake`'s data file (R-092). The contents are **pending** (c),
    until `doc-intake`'s document set is designed. Its place and form are
    fixed in C008-9a.
  - **Settings of both databases:**
    - tax is rounded per line (Odoo's `round_per_line`);
    - quantities and unit prices carry at most 2 decimal places;
    - amounts carry the currency's places.

    C-007's `totals_match` depends on these.
  - The generator calls no model (R-060). Every name in the seed is
    invented (R-062).
- **C008-9a `doc-intake`'s data file.**
  - **Where:** `doc-intake/data/odoo-seed.yaml`, in `doc-intake`'s folder.
  - **What it holds:**

    ```yaml
    vendors:    [{key: str, name: str, vat: str, country: str}]
    taxes:      [{key: str, name: str, rate: "21.00"}]
    currencies: ["EUR", "USD"]
    ```

    `key` is `doc-intake`'s stable name for the entry. The generator turns
    it into the record's external id.
  - **What survives a change to the file:** an entry whose `key` stays keeps
    its id across resets. A new entry gets a new id; a removed entry is gone
    after the next reset.
- **C008-10 The reset job.**

  | Item | Value |
  | --- | --- |
  | Image | Built from `odoo-copilot/reset/` with its Dockerfile, after its tests, and listed in `platform`'s images. The folder is **pending** `odoo-copilot`'s design (d) |
  | Command | The container's `args`: `reset --database oc_demo`, `reset --database di_demo`, or `reset --all`. The image's entry point is the same for all three |
  | What it does | Drops the project database, creates it from its template, copies the template's filestore, runs the generator for the day through JSON-2 as the seed user, and sets the reset marker. The marker is an archived contact with a fixed external id, which reads `resetting` from the restore until the last step (design, ADR-0005) |
  | Nightly | A CronJob in `odoo` at `0 3 * * *` with `timeZone: Etc/UTC`, `concurrencyPolicy: Forbid` and `startingDeadlineSeconds: 3600`, running `reset --all` (R-064) |
  | Early, or by hand | A Job made from the CronJob's template, named `reset-YYYYMMDDHH`. A second one in the same hour is refused by the cluster, by name (R-066, R-067). The backend may create such Jobs only as C008-0 says |
  | One reset an hour, in the job too | The nightly run's Job is named by the CronJob, so its name does not block a by-hand Job in the 03:00 hour. So the reset command itself also guards R-066. It holds a Postgres advisory lock while it runs. It skips a database whose reset marker (ADR-0005) already shows a reset in the same UTC clock hour |
  | Time limit | 15 minutes (`activeDeadlineSeconds: 900`), **estimate** |
  | Retries | none (`backoffLimit: 0`); the next run starts from scratch |
  | Memory | request 256 MiB, limit 384 MiB (R-101) |
  | Reads and writes | The four Odoo databases and the filestore. Never `oc_app` (R-057, R-123) |
  | Network | Odoo, Postgres and the telemetry collector only (R-122) |

- **C008-11 When a reset fails.** The project database is left as the
  failed run left it, and the next run starts from scratch. The backend's
  `/ready` reports that database as not usable, and the demo shows as
  offline until then (R-074). Odoo's pod stays ready (C008-16).

### Limits

- **C008-12 Memory.** Requests and limits:

  | Container | Request | Limit |
  | --- | --- | --- |
  | Odoo | 384 MiB | 640 MiB |
  | Postgres | 384 MiB | 768 MiB |
  | Reset job, while it runs | 256 MiB | 384 MiB |
  | Setup Job, once and after a rebuild | 1 GiB | 1.5 GiB |

  The backend's 384 MiB and the index-build job's 384 MiB are in the
  appendix. Together with Odoo and Postgres, the long-running containers
  stay within 1,792 MiB (R-101). All are **estimates** until measured.
  `platform` counts them, with its own containers and Chaos Mesh, at 6,112
  of 8,192 MiB.
- **C008-13 Disk.** Each volume is local storage on the node. k3s's
  local-path storage does not enforce a volume's size, so these sizes are
  declarations. Real use is measured weekly against `platform` R-069's
  100 GiB.

  | Volume | Size |
  | --- | --- |
  | Postgres data | 5 GiB |
  | Odoo filestore | 2 GiB |

### Keys

- **C008-14** Every key is a sealed secret, listed in `platform`'s key
  record, as development keys until go-live (platform R-081).
  `POSTGRES_SUPERUSER_PASSWORD` is held only by Postgres and the one-time
  setup Job in `odoo`, never in `odoo-copilot`.

  | Key | What it is for | Made by |
  | --- | --- | --- |
  | `ODOO_ADMIN_PASSWD` | Odoo's master password; the database manager is off (C008-3) | The owner |
  | `ODOO_DB_PASSWORD` | Odoo's role in Postgres | The owner |
  | `POSTGRES_SUPERUSER_PASSWORD` | Creating roles and databases at setup | The owner |
  | `RESET_DB_PASSWORD` | The reset job's role (C008-8) | The owner |
  | `ODOO_API_KEY_OC`, `ODOO_API_KEY_DI` | The backend's Odoo user in `oc_demo` and in `di_demo`, with the least rights the write list or C-007 needs (R-114). Held in `odoo-copilot` by the backend only | The owner, offline |
  | `ODOO_API_KEY_SEED` | The seed user, with the manager groups of sales, purchase, inventory and invoicing, and "Products / Create", for the generator and the marker. Held in `odoo` by the reset job only | The owner, offline |
  | `ODOO_API_KEY_OC_HASH`, `ODOO_API_KEY_DI_HASH`, `ODOO_API_KEY_SEED_HASH` | The three keys' hashes, in the form Odoo 20.0 stores them, which the setup Job writes into the templates. Held in `odoo` by the setup Job only | The owner, offline |
  | `OC_APP_WRITER_PASSWORD` | `oc_app`'s writer role (C008-8) | The owner |

### Readiness, addresses and ports

- **C008-15 Ports, inside the cluster only.**
  - Odoo: 8069, HTTP, for the JSON-2 API.
  - Postgres: 5432.
  - Odoo gets no public address, and nothing of this contract is reached
    through the tunnel (R-120; platform R-079).
- **C008-16 Readiness.**
  - **Odoo's pod:** ready at process level only, by Odoo's own health
    address on port 8069 (`/web/health`, **pending** a check on 20.0, (f)).
    A failed reset of one database must not make Odoo's pod unready, or
    both demos would lose Odoo.
  - **Each database's state** is the backend's to report, in its `/ready`.
  - **The demo,** named `odoo-copilot` in `platform`'s health answer: ready
    when the backend's readiness address says so (appendix; R-127).
- **C008-17 Data loss.** The owner accepts that the data of this contract
  is lost if the cluster is rebuilt, with no backup: the project databases,
  the templates and `oc_app` with its audit log (OQ-021, "cluster for both
  i guess"; platform R-079). A rebuild runs `reset --all`, and the indexes
  are built again (R-126).

## Appendix: this project's services

Not rules of this contract. They are what `platform` needs to describe
`odoo-copilot`'s own services on the cluster, by whichever contract the
register settles (platform recommends a `cluster` target in C-001, its
OQ-090).

| Item | Backend and MCP server | Index-build job |
| --- | --- | --- |
| Image | Built from `odoo-copilot/`, folder **pending** the design | The backend's image, another command |
| Runs | Always, one replica | Once per promoted version, named after the image's tag, after the services (platform OQ-088 (f)) |
| Memory | request 256 MiB, limit 384 MiB | request 256 MiB, limit 384 MiB |
| Network | Odoo, Postgres, the gateway, the count store, the collector (R-122) | The same |
| Keys | the gateway token and count-store secret under their existing names in `platform`'s key record (R-125), `ODOO_API_KEY_OC`, `ODOO_API_KEY_DI`, `OC_APP_WRITER_PASSWORD`, and the C-007 key's check value | the gateway token, the count-store secret, `OC_APP_WRITER_PASSWORD`, `ODOO_API_KEY_OC` |
| Namespace | `odoo-copilot` | `odoo-copilot` |
| Public address | One: `copilot.bok1c4.com`, one level under the domain for the free certificate, confirmed by the owner on 2026-12-09 ("Yes to all three") | None |
| Network note | The two Cloudflare destinations (gateway, count store) are a design point, since a NetworkPolicy cannot name hosts | The same |
| Port | 8080, HTTP: `/mcp` (C-007), the chat API, `/ready` (R-127) | None |
| Cluster rights | In `odoo` only: `get` on the reset CronJob by name and `create` on Jobs, under C008-0's admission policy (R-122 as amended by S-3, approved 2026-12-09) | None |
| Deploy | From the promoted ref `cluster/odoo-copilot` (R-124; platform OQ-088) | The same |

## Versioning

- **While Proposed,** the version is `0.x` and may change by agreement
  between `odoo-copilot` and `platform`.
- **On becoming Active,** it is `1.0`.
- **After that:** a changed version, module, database, limit, key or
  schedule is a change `platform` agrees to, because it changes what runs.
  The version is raised by one minor step for each.

## Pending questions

- (a) Whether the official `odoo` image publishes 20.0, and its digest
  (C008-1).
- (b) The Postgres major version Odoo 20.0 supports, and pgvector's version
  (C008-2).
- (c) `doc-intake`'s data file of vendors, taxes and currencies (C008-9).
- (d) The source folders of the reset job and the backend (C008-10,
  appendix).
- (e) Settled: the backend's public address is `copilot.bok1c4.com`, as
  C-007's C007-1 also says.
- (f) Odoo 20.0's health address (C008-16).
- (g) Proposed in the design (ADR-0004): the API users and their keys'
  hashes are made once in the templates, so no reset writes a key. Whether
  Odoo 20.0 stores and expires keys as assumed is checked in the design's
  T-02.
- (h) Settled: R-133 names this repository's images by tree tag, by
  amendment S-2, approved by the owner on 2026-12-09.

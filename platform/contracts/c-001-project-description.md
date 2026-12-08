# C-001 Deployment: the project description (`platform.yaml`)

> **Status: Active** since 2026-12-05 (D-069 in
> ../../shared/DECISIONS.md). A change to it is agreed by platform and
> every consumer whose approved spec refers to it.

- Schema: `platform/contracts/c-001-project-description.schema.json`
  (JSON Schema, draft 2020-12)
- Examples: `platform/contracts/examples/c-001/`
- Contract version: `schema_version: 1`
- Amended 2026-12-08, still `schema_version: 1`: the target `none`, for a
  project that is tested and evaluated in the gate and never deployed
  (spec amendment S-15 to R-003, approved by the owner in chat, "Approve
  both"; ../OPEN_QUESTIONS.md, OQ-083; asked for by `evals`, its P-006
  (a)). Every valid file stays valid with the same meaning, so the version
  stays 1 ("Versioning"). `evals` agreed by message on 2026-12-08
  ("agreed to the C-001 change (target none)"), and `ask-boris` and
  `site` the same day in the same words; nothing changes for either.
- Amended 2026-12-08, still `schema_version: 1`: the optional field
  `build_paths`, for a Railway service whose image is built from the
  repository's root (ADR-0009, accepted by the owner in chat, "Accept
  ADR-0009"; ../OPEN_QUESTIONS.md, OQ-084; asked for by `ask-boris`, its
  S-67). An optional field keeps every valid file valid with the same
  meaning, so the version stays 1. `evals` agreed by message on
  2026-12-08 ("agreed to the C-001 change (build_paths)"), and `site`
  the same day in the same words, and `ask-boris` too, which adds the
  field to its own description once its Dockerfile is on `main`.
- Amended 2026-12-08, still `schema_version: 1`: the optional field
  `release`, the command the gate runs on `main` with the production keys
  before a new version serves (spec amendment S-16, R-083, approved by the
  owner in chat, "Approve S-16, option 1"; ADR-0010, accepted, "Accept
  ADR-0010"; ../OPEN_QUESTIONS.md, OQ-085; asked for by `ask-boris`, its
  OQ-043). An optional field keeps every valid file valid with the same
  meaning, so the version stays 1. Takes effect once `evals`,
  `ask-boris` and `site` agree. `evals` agreed by message on 2026-12-08
  ("Evals agrees to the C-001 change adding the optional `release`
  field"); a project with target `none` is refused the field, so its own
  description is unaffected.
  `site` agreed the same day ("agreed to the C-001 change (release)"); it
  has no description in this repository and deploys from its own, so
  nothing changes for it.
  `ask-boris` agreed the same day ("ask-boris agrees to the optional
  C-001 field `release`"); it names its command once that command exists.
  With all three, the change takes effect.

## Purpose

How a project describes itself so it can be deployed. A project keeps one
file, `<project>/platform.yaml`, and is deployed using only that file and
the platform's own configuration (R-001). The register still says "so
GitOps can deploy it"; stage 1 has no GitOps, and P-002 asks for the new
wording.

## Provider and consumers

As in ../../shared/CONTRACTS.md:

- **Provider:** platform. It owns the schema and `platformctl`, the tool
  that checks a description and acts on it (ADR-0004).
- **Consumers:** evals, site, ask-boris, odoo-copilot, doc-intake,
  incident-agent. Each writes its own `platform.yaml`.

`site` lives in another repository (D-037). The spec's R-001 to R-006 apply
to projects in this repository; for `site` only the note to R-003 applies.

## Fields

The file is YAML. The schema describes the data it parses to. Unknown
fields are refused (`additionalProperties: false`).

| Field | Type | Required | Meaning | Serves |
| --- | --- | --- | --- | --- |
| `schema_version` | integer, exactly `1` | yes | Version of this contract the file is written against | Versioning |
| `project` | string; lower-case letters, digits, single hyphens; starts with a letter; up to 32 characters | yes | Name of the project. Must equal the folder the file sits in (checked by the tool). Used in deploys and as the project attribute of telemetry | R-001 |
| `service` | string; same form as `project` | yes | Name of the service on the host and in telemetry | R-001 |
| `target` | `railway`, `vercel` or `none` | yes | Hosting target the service is deployed to; `none` for a project that is tested and evaluated in the gate and never deployed (S-15) | R-003 |
| `tests` | non-blank string | yes | Command that runs the project's tests. Exit status 0 is a pass | R-004 |
| `evals` | non-blank string | no | Command that runs the project's eval set through the evals harness. Only its exit status is read (OQ-023). Absent when the project has no AI feature (D-018); the eval job is then skipped | R-005 |
| `release` | non-blank string | no | Command that writes the production data a new version needs before it serves (a migration, an index update). The gate's `release` job runs it on `main`, from the project's folder, after the version's tests and eval run passed, in the environment the eval run has (`EVALS_VENV`, from `evals/bin/install.sh <project>`), with the production library variables, telemetry and the project's `DATABASE_WRITER_URL`; never the serving `DATABASE_URL`. Only its exit status is read; the version is not deployed unless it is 0. Railway only | R-083 (ADR-0010) |
| `memory_budget_mb` | integer, at least 1 | Railway: yes (checked by the tool). Vercel: no. None: refused (checked by the tool) | Upper limit on the memory the service may use, in MB. Railway budgets together are at most 512 MB | R-028, R-035 |
| `keys` | list of unique strings, each `^[A-Z][A-Z0-9_]*$`, up to 64 characters | no (absent means none) | Names of the keys the service needs from its environment, as the variable names it reads. Never values | R-006 |
| `always_on` | boolean | no (absent means `false`) | Asks for a service that never sleeps. Exists only so it can be refused on Railway | R-050, R-026 |
| `volumes` | list of unique strings, each starting with `/` | no (absent means none) | Mount paths of stored volumes asked for. Exists only so they can be refused on Railway | R-027 |
| `build_paths` | list of unique paths inside the repository, each like `platform/lib/python/**` or a file, at least one | no | Repository paths, besides the project's folder, that the image is built from. Present: the image is built with the repository's root as context from `<project>/Dockerfile`; the Railway service's root folder is `/`, its Dockerfile path `<project>/Dockerfile`, its watch paths the project's folder and these (ADR-0009). Railway only | R-001 |
| `database` | boolean | no (absent means `false`) | Asks for a database on the host. Exists only so it can be refused on Railway. A database kept elsewhere, for example Supabase, is not declared here | R-027 |

Booleans are written `true` or `false`. Spellings like `yes` or `on` are
not used, since YAML parsers disagree about them.

## Which checks are the schema's and which are the tool's

**Decision.** The schema checks **shape**: which fields exist, their types,
the form of names, and the fixed list of targets. `platformctl validate`
(task T-06) checks **rules**: anything that depends on the target, on the
file's place in the repository, or on other descriptions. Each check lives
in exactly one place. The tool runs the schema first and turns each schema
error into its own message. It then applies the rules.

**Why.** The spec does not only ask for a refusal. It asks for particular
messages: the run "names the rule" (R-027, R-050), "says the budget is
missing" (R-028), "reports the target as unsupported" (R-003) and names the
invalid field (R-001, design "One description"). If the Railway rules were
written into the schema as `if`/`then` branches, a validator would report
them as generic failures such as "false was expected" or "'memory_budget_mb'
is a required property", far from the rule. The tool would then have to
reverse-engineer which branch failed, or repeat the rule in code, which
gives two sources of truth. The Railway rules are also policy (D-041) that
can change with the hosting stage, while the shape of the file is the
contract. Keeping them in the tool means a rule change does not change the
contract version.

The one exception is the target. Its list of values belongs to the contract
itself, since a consumer has to know which values exist. So it is an `enum`
in the schema, and that enum is the only list. The tool reads its
supported targets from the schema it embeds. When the schema error is an
`enum` failure at `/target`, the tool reports "target `<value>` is
unsupported (R-003); supported: railway, vercel".

| Check | Where | Message the tool gives | Requirement |
| --- | --- | --- | --- |
| File exists in `<project>/` | tool | description missing | R-001 |
| File is a YAML mapping | schema (`type: object`) | description empty or not a mapping | R-001 |
| Required fields present | schema (`required`) | names the missing field | R-001 |
| No unknown fields, including `watch_paths` | schema (`additionalProperties`) | names the unknown field | R-001 |
| Types, name patterns, non-blank commands, key-name form | schema | names the field and the expected form | R-001, R-006 |
| `schema_version` is 1 | schema (`const`) | names the supported version | Versioning |
| Target is railway, vercel or none | schema (`enum`) | target is unsupported | R-003 |
| None: no `always_on`, `volumes`, `database`, `memory_budget_mb` or `keys` | tool | names the setting as not applicable to a project that deploys nothing | R-003 (S-15) |
| `project` equals the folder name | tool | names both | R-001 |
| Railway: `memory_budget_mb` present | tool | memory budget is missing | R-028 |
| Railway: `always_on` not `true` | tool | names the rule (no always-on service on Railway) | R-050 |
| Railway: `database` not `true` | tool | names the rule (nothing stateful on Railway) | R-027 |
| Railway: `volumes` empty or absent | tool | names the rule (nothing stateful on Railway) | R-027 |
| Sum of Railway budgets in the repository at most 512 MB | tool | shows the sum | R-035 |
| `build_paths`: Railway only; no `.` or `..` part; each path and `<project>/Dockerfile` exist | schema (form) and tool | names the path or the Dockerfile, or the field as not applicable | R-001, R-003 (ADR-0009) |
| `release`: Railway only | tool | names the field as not applicable to Vercel or to a project that deploys nothing | R-083 (ADR-0010) |
| Every key in `keys` is present on the host | tool (`platformctl keys check`, T-07) | names the missing key, never a value | R-006 |

The examples under `examples/c-001/` each say in their first comment
whether the schema or the tool rejects them.

## What is deliberately not in the file

- **Settings typed on the host by the owner.** Sleeping when idle, watch
  paths as set on Railway, the spending alert and the hard limit. Railway's
  configuration file cannot express them, so the owner sets them from the
  list `platformctl railway plan` prints, and `platformctl railway verify`
  checks them every day (R-026, R-031, R-052; ADR-0004).
- **Watch paths.** Derived by the tool, never written: the project's folder
  and `platform/lib/`. A file that writes `watch_paths` is refused by the
  schema.
- **Secrets.** Only key names appear, in `keys`. Values live in the hosts'
  variable stores and in the GitHub environments (R-006, R-040, ADR-0005).
- **A telemetry stack.** R-027 also forbids one on Railway. Telemetry has no
  field here. It is caught by `platformctl railway verify`, which lists
  everything on the Railway account.
- **The environment.** Only production is deployed (OQ-016). No field
  chooses it.

## Versioning

- `schema_version` is required and is `1`.
- These changes keep version 1: adding an optional field, or relaxing a
  constraint so that every valid file stays valid with the same meaning.
- These changes raise the version: removing or renaming a field, making a
  field required, tightening a type or pattern, or changing a field's
  meaning. The tool then accepts the old version for a stated period, and
  the change is proposed to the coordinating session like any contract
  change.
- Changes to the tool's rules, such as the Railway rules or the 512 MB
  ceiling, do not change the contract version. They change the spec first.

## How a consumer uses it

1. Once C-001 is Active, add `<project>/platform.yaml` to your folder,
   starting from `examples/c-001/valid-railway.yaml` or `valid-vercel.yaml`.
2. Set `project` to your folder name, choose `target`, give your test
   command and, if you have an AI feature, your eval command. On Railway,
   give a memory budget.
3. List the names of the keys your service reads in `keys`. Ask the owner to
   put their production values on the host.
4. Check the file locally with `platformctl validate <project>`. The same
   check runs on every pull request as the `checks` job of `gate`.
5. Merge into `main`. The deploy goes ahead only if every job of `gate`
   passed.

## Open points

- The working directory of `tests`, `evals` and `release` is set here as the
  project's folder. The design does not state it.
- Decided by the owner on 2026-12-03 (OQ-037, spec amendment S-5 to
  R-003): on Vercel the tool refuses `always_on: true`, any entry in
  `volumes` and `database: true` as not applicable, and ignores a memory
  budget, which does not count towards R-035. These are tool checks, like
  the Railway rules; the schema accepts the fields on either target.
- Decided by the owner on 2026-12-08 (OQ-083, spec amendment S-15 to
  R-003): with the target `none` the tool refuses `always_on: true`, any
  entry in `volumes`, `database: true`, a memory budget and any key, as not
  applicable to a project that deploys nothing. Unlike Vercel's budget, a
  budget is refused rather than ignored, since nothing runs to keep it.
  `service` stays required: it names the project in its telemetry.

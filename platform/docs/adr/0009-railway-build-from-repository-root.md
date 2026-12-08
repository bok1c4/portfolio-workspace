# ADR-0009: A Railway service may be built from the repository's root

- Status: Accepted 2026-12-08 by the owner in chat ("Accept ADR-0009"),
  as an amendment of the design, with the change to C-001 it needs, which
  takes effect once C-001's consumers agree. Asked for by `ask-boris`
  through the coordinating session at the owner's word ("Yes, send it";
  ask-boris OQ-039, P-010 (p), S-67; platform OQ-064 (p), OQ-084).
- Date: 2026-12-08
- Amends: the design's "Which service deploys" (a service's watch paths
  are its project's folder and `platform/lib/`) and what `platformctl
  railway plan` and `railway verify` print and compare (T-06, T-18).
- Related: R-001, R-002, R-003, R-006, R-026, R-027, R-035, C-001, C009-1,
  OQ-063 (c), OQ-064 (p), OQ-084

## Context

`railway plan` gives every Railway service its project's folder as root
folder and `<project>/**` and `platform/lib/**` as watch paths, and
`railway verify` fails a service whose root folder or watch paths differ.
The Dockerfile path is not printed and not checked; the owner sets it by
hand (the probe's is `examples/probe/Dockerfile`, relative to its root
folder `/platform`, OQ-063 (c)).

`ask-boris`'s image installs platform's Python library from the same
commit (C009-1) and checks its lock against the harness's, so its build
needs files outside its folder: `platform/lib/python`, `platform/config`
and `evals/harness/requirements.lock`. A build whose root folder is
`ask-boris/` cannot read them. Its Dockerfile (pull request 280, its S-67)
is built with the repository's root as context:
`docker build -f ask-boris/Dockerfile .`.

## Decision

1. **C-001 gains one optional field, `build_paths`.** A list of the
   repository paths, besides the project's own folder, that the service's
   image is built from, for example `platform/lib/python/**` or
   `evals/harness/requirements.lock`. Its presence means the image is
   built with the repository's root as context from `<project>/Dockerfile`.
   Absent, nothing changes. `schema_version` stays 1: every valid file
   stays valid with the same meaning (C-001, "Versioning").
2. **`platformctl validate` (tool rules, R-001).** `build_paths` only with
   the target `railway`; with `vercel` it is not applicable, and with
   `none` it is refused like every deploy-only field (S-15). Each entry is
   a relative path inside the repository, with no `..`, no leading `/`,
   and `**` only as its last part; the folder or file it names exists; and
   `<project>/Dockerfile` exists.
3. **`railway plan`.** For a description with `build_paths`: root folder
   `/` (the repository's root), Dockerfile path `<project>/Dockerfile`,
   watch paths `<project>/**` followed by `build_paths` as written, and no
   automatic `platform/lib/**`, since the Dockerfile says what it copies.
   Without `build_paths`, as today. The plan gains a field, the Dockerfile
   path, printed only when platform knows it.
4. **`railway verify`.** It compares the root folder and watch paths with
   the plan as today, reading the repository's root as `/` or empty, and
   for a service with a known Dockerfile path also compares Railway's
   `dockerfilePath`.
5. **What the deploy needs from a description, unchanged.** A memory
   budget (R-028; `ask-boris`'s 256 MB and the probe's 32 MB are 288 of
   the 512 of R-035); no `database`, since a database kept elsewhere is not
   declared (C-001; `ask-boris`'s is on Neon, C-011); and `keys`, the names
   of the secrets the service reads on its host (R-006).

## Alternatives considered

- **A rule taken from where the Dockerfile sits.** The probe's Dockerfile
  is not at its project's top either, so no place tells one build from
  another. Rejected.
- **Every Railway service built from the repository's root.** Simpler to
  state, but it changes the probe's Dockerfile and its live service for no
  need of its own. Rejected for now; `build_paths` lets a project choose.
- **Platform's configuration holding each project's build.** R-001 allows
  it, but it puts one project's build in another project's file. Rejected.
- **Watch paths in the description, with the root folder and Dockerfile
  path still set by hand.** Leaves two settings `verify` cannot check.
  Rejected.

## Consequences

- `ask-boris` adds `build_paths` and `keys` to its description when its
  service is created; nothing is created on Railway before the owner says
  so, and a production deploy waits for the go-live rotation (R-041;
  `production_pending_providers: [neon]`).
- A change to `platform/lib/python/`, `platform/config/` or the harness's
  lock redeploys `ask-boris`; a change to `platform/lib/go/` no longer
  does, which is right, since its image does not contain it.
- C-001 changes, so `evals`, `ask-boris` and `site` agree before it takes
  effect (D-069), and the coordinating session updates the register.
- Cost of the build: one pull request of about 150 lines with tests
  (schema, `validate`, `railway plan`, `railway verify`, C-001's text and
  examples). It touches `platform/internal/` and `platform/contracts/`, so
  its merge starts `ask-boris`'s eval run (about 275 units).
- Unconfirmed until a service is created: that Railway accepts `/` as a
  root folder with a Dockerfile path below it, and reports it back as `/`
  or empty.

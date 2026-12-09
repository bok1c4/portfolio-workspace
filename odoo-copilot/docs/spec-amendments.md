# Spec amendments: odoo-copilot

Changes to the approved SPEC.md, each approved by the owner before SPEC.md
is changed (D-019). Newest last.

## S-1: Two more refusal codes for C-007 (R-091)

- Status: Approved 2026-12-09 by the owner ("Yes to all three", in this project's chat on 2026-12-09), applied to SPEC.md
- Raised by: `doc-intake`'s checks of C-007, versions 0.1 and 0.2, relayed
  by the coordinating session.
- Change: R-091's list of codes gains:
  - `odoo_unreachable`: Odoo cannot be reached now, including during a
    reset;
  - `invalid_request`: the request breaks C-007's shapes, and nothing
    reaches Odoo.

  R-091's other text is unchanged, and its acceptance gains:
  - Given a request with 51 lines, when it arrives, then it is refused with
    `invalid_request`, and Odoo is not called.
- Why: without them, a reset and a malformed request have no defined
  answer, and `validation_error` means Odoo's own refusal.

## S-2: This repository's images by tree tag (R-133)

- Status: Approved 2026-12-09 by the owner ("Yes to all three", in this project's chat on 2026-12-09), applied to SPEC.md
- Raised by: `platform` stage 2's check of C-008, version 0.1, relayed by the
  coordinating session.
- Change: R-133 becomes: "The eval command and C-008 shall name an image
  from another party by digest, never by tag alone. An image built from
  this repository shall be named by the tree tag of its sources (`platform`
  R-076)." Its acceptance becomes: "Given the files that name images, when
  they are read, then every other party's image has a digest, and every
  image of this repository has a tree tag."
- Why: `platform`'s cluster check refuses this repository's own images by
  digest. Their tree tag already pins them to their sources.

## S-3: Two namespaces on the cluster (R-122)

- Status: Approved 2026-12-09 by the owner ("Approve S-3", in this project's
  chat), applied to SPEC.md
- Raised by: the coordinating session's review, after C-008 version 0.2
  (C008-0) took `platform` stage 2's security finding.
- Change: R-122's opening and first two limits become:
  - "The project's backend and index-build job shall run in their own
    namespace, `odoo-copilot`. Odoo, its Postgres and the reset job run in
    a namespace of their own, `odoo` (C-008, C008-0)."
  - The network limits are unchanged.
  - "Rights on the cluster's API: none, except, for the backend in `odoo`,
    `get` on the reset CronJob by its name and `create` on Jobs, admitted
    only as C008-0's admission policy says."

  Its acceptance gains: "Given the backend's service account, when it tries
  to create in `odoo` a Job with another image, command or name, or to read
  a secret there, then it is refused."
- Why: as approved, R-122 speaks of one namespace and of "creating its own
  reset jobs". C008-0 moves Odoo and the reset Jobs into `odoo`, so that a
  compromised backend cannot start a pod of its choosing next to Odoo's
  keys.
- R-123 still holds as written: the audit log and indexes are in `oc_app`,
  under their own role, which the reset job's role cannot change (C008-8).

## S-4: R-114 names the service, and the jobs' stated exceptions

- Status: Approved 2026-12-09 by the owner ("Approve S-4 and S-5", in this project's chat), applied to SPEC.md
- Raised by: the coordinating session's review of the design (finding D8).
- Change: R-114 becomes three sentences:
  - "The backend and the index-build job shall read and write Odoo's data
    only through Odoo's JSON-2 API, as a user with the least rights the
    write list or C-007 needs, and shall have no access to Odoo's
    databases."
  - "The reset job shall use only database-level operations on `oc_demo`
    and `di_demo`, dropping and creating them from their templates, and
    otherwise only JSON-2 as the seed user."
  - "The one-time setup Job, which builds the templates, may write the API
    keys' hashes into them by SQL."

  The acceptance is unchanged, and gains: "Given the reset job's role, when
  it tries to change a table in an Odoo database, then it is refused."
  Also, R-121's eval entry point reads its own throwaway database directly,
  which R-114 does not govern, because it is not the service.
- Why: as approved, R-114 says "the system" has no access to Odoo's
  databases. The reset must drop and create them, and the templates must
  hold the API keys (design, ADR-0004).

## S-5: A ceiling on C-007's bills per reset period

- Status: Approved 2026-12-09 by the owner ("Approve S-4 and S-5", in this project's chat), applied to SPEC.md
- Raised by: the coordinating session's review of C-007 (finding C1).
- Change:
  - **A new requirement, R-097.** "The MCP server shall create at most 300
    bills through C-007 in one reset period of `doc-intake`'s database, and
    shall refuse the next request with `period_limit`, writing nothing."
    Acceptance: "Given 300 bills made since the last reset, when a valid
    request arrives, then it is refused with `period_limit`." Verified by:
    test.
  - **R-091** gains the code `period_limit`.
- Why: nothing on this path calls a model, so D-047's limits do not bound
  it. A script through `doc-intake`'s pages could otherwise create bills
  without bound for up to an hour.

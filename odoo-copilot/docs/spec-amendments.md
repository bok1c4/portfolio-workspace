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

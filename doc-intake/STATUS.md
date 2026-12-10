# Status: doc-intake

- Last updated: 2026-12-10
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-08 |
| Spec | Approved 2026-12-09 |
| Design document | Approved 2026-12-10 |
| Code | Step 1 in progress: T-01 and T-02 merged, T-03 in review |
| Eval set and published result | None |
| Live deployment | None |

## Now

SPEC.md is approved (owner, 2026-12-09, "Approve the spec"): 63
requirements, written from the approved brief and from `odoo-copilot`'s
contract files for C-007 and C-008 at version 0.3. The five choices no
decision settled were confirmed before it ("Yes, all five"): nothing of a
visitor's corrections is kept on this project's servers and a review item
lives 24 hours (OQ-023), 12 eval cases at 5 of 9 and 2 of 3 (OQ-022), one
read is one question (OQ-018), 192 MB of memory (OQ-024) and 120 seconds
for a read.

Since the brief was approved, three things it left open were settled, and
the brief is not edited for them: one approval step (OQ-017, the owner's
"One step", 2026-12-09); P-001 to P-003 applied on 2026-12-08 (D-049, SQ-016,
D-075); and C-007 and C-008 have files.

## Next

The design is approved (owner, 2026-12-10, "Approve the design"). D-022 as
amended on 2026-12-10 lets this project build step 1 only, tasks T-01 to
T-05; later steps are decided again. The owner said "Start T-01" in this
session's chat on 2026-12-10.

- T-01 and T-02 are merged (workspace pull requests 376 and 377). T-03,
  the records and the rendered fixed set, is in review; it started on the
  owner's "Start T-03". Then T-04 and T-05, each tests first in its own
  pull request, each started on the owner's word.
- The owner's one check on VIES of the eight vendors' VAT numbers
  (`data/vendors.yaml`, `vies`), and of the ninth, `NL567890120B01`,
  printed on `inv-013` for a vendor the seed leaves out on purpose.
- Spec amendment S-1 (`docs/spec-amendments.md`) waits for the owner. Step
  1 does not depend on it.

## Blocked on

- For the eval set to run: an addition to C-005 and C-010 for extracted
  fields, to agree with `evals` (OQ-021, P-004).
- For step 2: a change to C-001 for two services and a Vercel deploy,
  which `platform` puts to the owner (OQ-011 (b)).
- For step 2: the link from the site, in the site's slice for demos
  (D-075).
- For step 3: C-008 Active, and the Odoo demo with this project's database
  on the stage 2 cluster.
- For the build: D-022.

# Spec amendments: doc-intake

Changes to the approved SPEC.md, each approved by the owner before SPEC.md
is changed (D-019). Newest last.

## S-1: R-061 for an unknown outcome; C-007 at 1.0; three passages made current

- Status: Proposed 2026-12-10, for the owner in this project's chat
- Raised by: the approved design (`docs/design.md`, "Where a review lives"
  and "Open questions"), whose change to R-061 the owner agreed to on
  2026-12-10 ("Yes, all six"); the coordinating session, for C-007's
  version; `platform`'s checks and `odoo-copilot`'s answer recorded under
  OQ-011, OQ-025 and OQ-026.
- Changes one requirement's behaviour (part 1). Parts 2 to 6 correct text
  and change no requirement.

### 1. R-061: an item whose draft outcome is not known keeps its values

R-061's second acceptance criterion:

> Given an accepted, rejected or expired review item, when the browser's
> stored data is read, then it holds none of that item's values.

becomes two:

> - Given a rejected or expired review item, or an accepted one whose
>   draft was created or finally refused, when the browser's stored data
>   is read, then it holds none of that item's values.
> - Given an accepted review item whose draft's outcome is not known
>   (R-039), when the browser's stored data is read within the item's 24
>   hours, then it holds the values that were sent and the item's id,
>   and nothing else of the item; once the outcome is settled or the 24 hours have passed, it
>   holds none of them.

"Finally refused" means a refusal of R-038's first four cases. The
requirement's sentence and its other criteria are unchanged.

- Why: sending again (R-039) must send the same values, and the backend
  keeps none (R-060). Without this, an unknown outcome could never be
  settled. The values stay only in the visitor's own browser, and never
  past the item's 24 hours, so D-049 as amended for this project still
  holds.

### 2. C-007 read at version 1.0

In "Interfaces", C-007's row becomes:

> | [C-007 Draft record creation](../odoo-copilot/contracts/c-007-draft-record-creation.md), version 1.0 | Consumer | Active | R-030 to R-043. The same text as version 0.3, which this spec was written against; it asks no change |

and C-008's row reads "version 0.4", with the note "Version 0.4 changes
only the seed user's rights, nothing this project uses". The opening
paragraph's "both at version 0.3" becomes "C-007 at version 0.3, now 1.0
with the same text, and C-008 at version 0.3, now 0.4".

- Why: C-007 became Active on 2026-12-09 (D-069) and its file was
  renumbered 1.0 without a change of text (`odoo-copilot` pull request
  358). C-008 0.4 adds a right for its seed user only.

### 3. R-005's "Needs" line

The "Needs" line is removed. The criterion is unchanged. In its place:

> - The form of a number: a real country's form with a valid checksum,
>   made from a plain ascending run of digits. Odoo 20.0 refuses a prefix
>   no country uses when the vendor has a country, which the seed file
>   always gives (OQ-026).

- Why: the line described a form `odoo-copilot` found Odoo refuses.

### 4. "What this spec rests on"

The section becomes:

> Every read sends a page as an image through `platform`'s library
> (C-009). `platform` checked it in development (OQ-011):
>
> - a full A4 invoice page at 150 dpi, clean and degraded, is read as a
>   `data:` address in about 11 seconds for 16 to 17 units, and refused as
>   an `https` address;
> - with a JSON schema asked for, the clean page's answer was plain JSON
>   with every value right.
>
> Not seen: a refusal for quota, and the answers for degraded scans in
> full. The eval set measures the latter.

- Why: what it said was not seen has been seen.

### 5. "Production allowance"

Its first bullet becomes:

> - **One read** is one question and usually one call with an image, at
>   about 17 units a page, measured once in development (OQ-025).

- Why: the cost was unknown when the spec was written.

### 6. "What one run costs"

The first paragraph becomes:

> About 17 units a page, measured in development (OQ-025). Twelve reads
> use about 200 units, and about 410 if every answer needed a second
> call, within 1,000 (R-053). The first run of the eval set is the
> measurement. If it does not fit, the number of cases goes down.

and in the second paragraph "With this project's 540 to 1,080 beside them"
becomes "With this project's 200 to 410 beside them".

- Why: the estimate of 540 to 1,080 assumed 45 units a call.

### Not changed

The thresholds, the cases, and every other requirement.

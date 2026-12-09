# ADR-0003: Import repair by cell patches

- Status: Accepted 2026-12-09, with the design's approval
- Date: 2026-12-09
- Related: R-020 to R-024, R-104, OQ-018

## Context

A repaired file must keep every row and every cell that was not at fault
(R-024), must pass Odoo's own dry run (R-023), and each model call must stay
under 5,000 estimated input tokens (R-104). A file may have 500 rows.

## Decision

1. Run Odoo's dry run on the original file.
2. Give the model only the header, the error messages, the rows with errors
   and up to 5 other rows.
3. The model returns patches: row, column and new value.
4. Code applies the patches to the original rows, and runs the dry run
   again.
5. At most two rounds. If errors remain, no file is offered.

## Alternatives considered

- **The model rewrites the whole file.** It can drop or reorder rows and
  change good cells, and a 500-row file does not fit one call.
- **Rules without a model,** such as fixing date formats and country names.
  They solve the easy faults but not a wrong column mapping or a value that
  needs the field's meaning. They may be added later as a first pass that
  saves model calls.

## Consequences

- R-024 holds by construction, and the eval checks it (`rows_kept`,
  `columns_unchanged`).
- A fault that needs a new column or a split row cannot be repaired. It is
  reported, and that is a stated limit.

# ADR-0005: A reset marker starts the audit log's periods

- Status: Accepted 2026-12-09, with the design's approval
- Date: 2026-12-09
- Related: R-053, R-057, R-083, R-114, R-123, OQ-020

## Context

At each reset, the audit log keeps its entries but clears the written
values of the period that ended (R-053). C-007's idempotency keys of
`di_demo` are forgotten too (R-083). The reset job must not change the
audit database (R-123). A database is half-seeded while the generator runs.
The backend's Odoo user has the least rights the write list needs (R-114),
and Odoo's `ir.config_parameter` is readable only by its system group.

## Decision

1. **The carrier.** The marker is an archived contact (`res.partner`) with a
   fixed external id. Its `ref` field holds the marker's value. The
   backend's least-rights user can read contacts, and an archived one is
   left out of the agent's searches. The write list's checks refuse any
   proposal on it. An import file with a row carrying its external id, or
   any id in the reserved namespace `__odoo_copilot__`, is refused whole,
   since Odoo's import updates an archived record by external id.
2. **Its values.**
   - The template's marker reads `resetting`, so a restored database reads
     `resetting` from the moment it exists.
   - The reset job sets a new random id (128 bits) as its last step,
     through JSON-2 as the seed user. No visitor can guess it, and reading
     it gives nothing.
3. **The backend reads the marker** every 60 seconds, and in every write's
   own request just before the write (ADR-0002).
   - **When it changes to a new id,** the backend closes the period, opens a
     new one, sets the closed period's `written_values` to null, and forgets
     that database's C-007 keys.
   - **While it reads `resetting`,** `/ready` reports that database as not
     usable, and no write is carried out.

## Alternatives considered

- **`ir.config_parameter`.** It would need a system-group read for the
  backend's user, which would also expose Odoo's secret parameters.
- **The reset job writes to `oc_app` itself.** That breaks R-123 and the
  separation of roles.
- **The backend resets on its own schedule.** Two clocks for one event; a
  manual or early reset would be missed.

## Consequences

- No write can land on a half-seeded database, or replay across a reset.
- Opening a new period can lag the reset by up to 60 seconds. No write
  happens in that gap, because every write reads the marker first.
- If the backend is down during a reset, the change is noticed at start-up.
- Whether the least-rights user can read the archived contact on 20.0 is
  checked in T-02.

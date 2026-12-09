# ADR-0005: A reset marker starts the audit log's periods

- Status: Proposed
- Date: 2026-12-09
- Related: R-053, R-057, R-083, R-123, OQ-020

## Context

At each reset, the audit log keeps its entries but clears the written
values of the period that ended (R-053). C-007's idempotency keys of
`di_demo` are forgotten too (R-083). The reset job must not change the
audit database (R-123).

## Decision

1. The reset job writes a new random id into Odoo's `ir.config_parameter`
   `odoo_copilot.reset_id` of the database it reset, as its last step.
2. Every 60 seconds the backend reads that parameter for each database.
   When it changes, the backend closes the period, opens a new one, sets the
   closed period's `written_values` to null, and forgets that database's
   C-007 keys.

## Alternatives considered

- **The reset job writes to `oc_app` itself.** That breaks R-123 and the
  separation of roles.
- **The backend resets on its own schedule.** Two clocks for one event; a
  manual or early reset would be missed.
- **The backend notices that records disappeared.** Fragile, and slow.

## Consequences

- A gap of up to 60 seconds between a reset and the new period. A write in
  that gap is counted in the old period, and cleared with it.
- If the backend is down during a reset, the change is noticed at start-up.

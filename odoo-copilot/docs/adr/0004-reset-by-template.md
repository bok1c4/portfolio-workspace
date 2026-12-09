# ADR-0004: Reset by template, then the generator

- Status: Proposed
- Date: 2026-12-09
- Related: R-060 to R-067, R-093, C-008 (C008-10, pending (g))

## Context

A reset must bring a project database back to the seed of the day, within
C-008's 15-minute limit, with the same ids for `doc-intake`'s vendors,
taxes and currencies (R-093). Installing Odoo's modules takes minutes. The
backend reaches Odoo only with API keys (R-114), and a restored database
does not hold keys made after its template.

## Decision

1. **Templates.** A template database per project holds the installed
   modules, Odoo's sample data and the backend's API user. It is built once
   by the reset job's bootstrap.
2. **A reset:**
   1. drops the project database and creates it again from its template;
   2. copies the template's filestore;
   3. gives the API user its key again;
   4. runs the generator for the day.
3. **The key.** Odoo stores an API key as a hash in its own table. The reset
   job writes the hash of the sealed key into the restored database, in the
   form Odoo 20.0 uses.
4. **Stable ids.** The generator creates `doc-intake`'s vendors, taxes and
   currencies in a fixed order with fixed external ids, so their ids repeat
   (R-093).

## Alternatives considered

- **Install the modules at every reset.** Simple, but several minutes each
  time, and ids may still drift.
- **Create a new API key at every reset, and hand it to the backend.** The
  reset job cannot write the cluster's secrets (R-122), and the backend
  would need a key-passing path.
- **Shift the dates in SQL instead of generating again.** Cheaper, but it
  touches many tables in Odoo's own layout, and R-061's "relative to the
  reset day" is clearer as generation.

## Consequences

- A reset takes seconds plus the generator's time, estimated at 1 to 3
  minutes.
- **Step 2.3 depends on how Odoo 20.0 stores API keys.** It is tested on
  every Odoo image change (design, "Risks").
  - **Fallback:** the reset job makes a new key with Odoo's own method and
    stores it in `oc_app`'s key table, which the backend reads at the next
    period. That gives the reset job a narrow write right in `oc_app`,
    which R-123 would then need to allow.

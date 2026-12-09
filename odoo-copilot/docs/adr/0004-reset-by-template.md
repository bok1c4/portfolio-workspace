# ADR-0004: Reset by template, then the generator

- Status: Accepted 2026-12-09, with the design's approval
- Date: 2026-12-09
- Related: R-060 to R-067, R-093, R-114, C-008 (C008-8, C008-10, pending (g))

## Context

A reset must bring a project database back to the seed of the day, within
C-008's 15-minute limit, with the same ids for `doc-intake`'s vendors,
taxes and currencies (R-093). Installing Odoo's modules takes minutes. The
backend reaches Odoo only with API keys (R-114), and a key not in the
template is lost by a restore.

## Decision

1. **Templates, built once.** The one-time setup Job in `odoo` builds a
   template per project database. Each holds:
   - the installed modules and Odoo's sample data;
   - three API users: the backend's user for `oc_demo`, its user for
     `di_demo`, and the seed user.

   The owner makes each key offline, seals the key for whoever uses it, and
   seals only its hash for the setup Job. The setup Job writes the hashes
   into the template in the form Odoo 20.0 stores them. Every restore then
   already holds the keys, and no reset writes a key.
2. **A reset** does only database-level operations and JSON-2 calls:
   1. `DROP DATABASE … WITH (FORCE)`, which ends Odoo's open connections;
   2. `CREATE DATABASE … TEMPLATE …_template OWNER <reset role>`, then the
      grants to Odoo's role;
   3. a copy of the template's filestore;
   4. the generator, through JSON-2 as the seed user;
   5. the marker (ADR-0005).
3. **The reset role,** narrow enough that R-114's acceptance holds (S-4):
   - It has `CREATEDB` and `pg_signal_backend`, which lets it end Odoo's
     connections for the forced drop. It has no membership in Odoo's role.
   - It owns `oc_demo` and `di_demo` themselves, and creates them with
     `CREATE DATABASE … TEMPLATE …_template OWNER <reset role>`. Owning a
     database gives no right on its tables. The tables keep Odoo's role as
     owner when copied, and the setup Job sets the `public` schema's owner
     to Odoo's role in the templates.
   - After creating each, it grants Odoo's role `CONNECT`, `CREATE` and
     `TEMPORARY` on it.
   - The templates are marked `datistemplate`, so it may copy them without
     owning them. It never touches `oc_app`.
4. **Stable ids.** The generator creates `doc-intake`'s vendors, taxes and
   currencies in a fixed order with fixed external ids, so their ids repeat
   (R-093).

## Alternatives considered

- **Install the modules at every reset.** Simple, but several minutes each
  time, and ids may still drift.
- **Write the key's hash at every reset** (this ADR's first draft). It puts
  SQL on Odoo's tables into every reset, and the hash in the reset job.
- **Create a new API key at every reset, and hand it to the backend.** The
  reset job cannot write the cluster's secrets (R-122), and the backend
  would need a key-passing path.
- **Shift the dates in SQL instead of generating again.** Cheaper, but it
  touches many tables in Odoo's own layout.

## Consequences

- A reset takes seconds plus the generator's time, estimated at 1 to 3
  minutes. The reset job holds the seed user's key, and no hash.
- **Odoo on a database it does not own.** T-03's integration test proves
  that Odoo 20.0 runs normally on a database its role does not own, and
  that the reset role cannot change a table. If Odoo needs to own its
  database, the owner is brought a reworded acceptance for R-114.
- **Writing the hashes depends on how Odoo 20.0 stores API keys.** It
  happens only in the setup Job, and is tested in T-02 and on every Odoo
  image change.
- **Key expiry.** If Odoo 20.0 caps an API key's life, the keys are made
  with the longest life allowed. The owner is warned 15 days before expiry,
  makes new keys and hashes, and the setup Job rebuilds the templates.
- **The exceptions to R-114.** The setup Job's SQL on Odoo's tables, and
  the reset job's database-level operations, are stated in R-114 by
  amendment S-4, approved by the owner on 2026-12-09.

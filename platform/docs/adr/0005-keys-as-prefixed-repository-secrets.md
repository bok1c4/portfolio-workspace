# ADR-0005: Keys are repository secrets with an environment prefix

- Status: Proposed
- Date: 2026-12-03
- Related: R-006, R-039, R-040, R-041, D-021, OQ-032

## Context

Every provider has two sets of keys, development and production, and no
key is ever committed. GitHub's deployment environments, which give each
environment its own secrets and approval rules, can be configured only for
public repositories on the free plan; the workspace repository is private
(D-021) and a paid plan is outside the budget (D-020). GitHub's own secret
scanning is likewise not offered for a private repository owned by a user
on the free plan (GitHub's documentation, read 2026-12-03).

## Decision

CI keys are repository secrets named `DEV_<PROVIDER>_<NAME>` and
`PROD_<PROVIDER>_<NAME>`, and deployed services read production keys from
the host's own variable store. A file in the repository records every
key's name, identifier, provider, environment and dates, never its value,
and is checked before a production deploy and by the client library.

## Alternatives considered

- **GitHub environments.** Not available without making the repository
  public or paying.
- **An external secret manager.** Another provider and another account for
  a handful of keys.
- **Making the repository public now.** Would give environments, branch
  protection and secret scanning for free, but D-021 keeps it private. Put
  to the owner as OQ-032.

## Consequences

- Separation between the two sets rests on naming and on which secrets a
  job is given, not on a wall GitHub enforces. Any workflow in the
  repository could read a `PROD_` secret if written to.
- The owner enters every key twice at most: once in GitHub or the host,
  once as a line in the record.
- A secret scanner runs in CI on every change, with found values masked.
  It can fail a pull request and stop a deploy, but cannot stop a merge
  (OQ-032).

# ADR-0001: The site is built as static files only

- Status: Accepted
- Date: 2026-12-06
- Related: R-001, R-019, R-060, D-067, OQ-037

## Context

The spec forbids server code: every page is built ahead of time and nothing
runs on a server when a page is requested (R-060, from D-067). The site
today is a Next.js application whose pages are already made at build time,
but it is deployed as an application: the hosting keeps a server function
ready for anything that is not a prepared page, and the Docker image runs a
Node server. A test cannot easily prove that such a deployment never runs
code.

## Decision

The site is exported as static files. The build's output is a folder of
HTML, scripts, styles and data files, and that folder is all that is
deployed. The Docker image is changed to serve the same folder (owner,
OQ-037).

## Alternatives considered

- **Keep the application form and add no server routes.** Nothing stops a
  later change from adding one, and the hosting still deploys a function.
  R-060 would rest on review, not on a test.
- **Another static site generator.** The owner chose to extend the existing
  site, not rebuild it (D-064).

## Consequences

- R-060 becomes a test: the output folder holds no function.
- Pages are readable without scripts (R-019) by construction.
- Anything that needs a server is impossible until a spec change: no
  redirects decided by code, no per-request "not found" page. R-017 was
  written with that in mind.
- The site's two generated images must be made at build time. Whether the
  existing image routes do that under export is unconfirmed (design,
  "Risks"); task T-01 tries it first.
- The Docker image no longer runs Node.

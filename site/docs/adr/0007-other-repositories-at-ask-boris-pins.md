# ADR-0007: Other repositories are read at ask-boris's pins

- Status: Accepted, with spec amendment S-2 (owner, in chat, 2026-12-07)
- Date: 2026-12-07
- Related: S-2, R-071, R-074, OQ-045, C-006, C-014, ADR-0002

## Context

S-2 gives each of the owner's other public repositories an architecture
page made from its README and documents. The site needs to know which
repositories, which files, and at which version. ask-boris already keeps
exactly that list for its index, in `ask-boris/sources/sources.yaml`:
each `other_repository` entry with a commit and `include` patterns, moved
by a pull request the owner merges, at most weekly (ask-boris OQ-038).

## Decision

The site reads the `other_repository` entries of that file at the built
workspace commit, and fetches each repository with Git at its pinned
commit, keeping only the files that match its patterns.

## Alternatives considered

- **Each repository's default branch, as it is when the site builds.**
  Always current, but a change reaches the site with no review, and the
  site can show text ask-boris does not cite.
- **The site's own list in its repository.** Two lists of the same
  repositories, which drift; and a second place the owner has to update.

## Consequences

- The site and ask-boris show and cite the same text.
- A README rewrite shows on the site only once its pin moves. On
  2026-12-07 five READMEs were rewritten after their pins, so the pages
  will show the older READMEs until ask-boris moves those pins.
- The site depends on a file ask-boris owns. That is an interface
  between two projects and needs an entry in the contracts register
  (P-016) before it is built against (root rule 2).
- A repository that cannot be fetched fails the build; the live site
  stays as it was.

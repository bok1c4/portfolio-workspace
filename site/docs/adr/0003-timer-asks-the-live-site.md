# ADR-0003: The timer compares the workspace with what the live site says it was built from

- Status: Accepted
- Date: 2026-12-06
- Related: R-020, R-021, R-059, D-071, OQ-031

## Context

The site must show a change in the workspace within 6 hours with nobody
acting (R-020), must not deploy when nothing changed (R-021), and nothing
in the workspace may notify the site (D-071). So the site's repository has
to find out by itself, on a timer, whether to build. For that it must know
what the live site was built from.

## Decision

Every build writes the commit ids it read into a static file of the site,
`/build.json`. A scheduled job in the site's repository, every 3 hours,
reads that file from the live site, asks the workspace for the current ids
of `main` and the results branch, and goes on to build and deploy only when
one differs. If the file cannot be read, it builds.

## Alternatives considered

- **Remember the last ids in the site's repository** (a file on a branch, a
  repository variable, a cache). A second record can disagree with what is
  really live, for example after the owner promotes an older deployment by
  hand.
- **Build on every timer run.** Eight deploys a day for nothing, each
  spending one of the hosting's 100.
- **Compare only the files the site shows.** Fewer builds, since most
  commits on `main` touch code the site does not show. It needs the fetch
  before the decision and a rule for what counts. Left for later if the
  number of deploys becomes a problem.

## Consequences

- The record cannot drift: the live site is the record.
- Any commit on the workspace's `main` causes a build at the next timer
  run, at most 8 a day from the timer.
- `/build.json` is public. It holds commit ids and a time, nothing else.
- GitHub may run a timer late and stops timers in a repository that has
  been quiet for 60 days (design, "Risks").

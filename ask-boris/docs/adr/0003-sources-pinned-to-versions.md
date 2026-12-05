# ADR-0003: Sources are pinned to versions in one file

- Status: Proposed
- Date: 2026-12-05
- Related: R-004, R-017, R-018, R-019, D-060, D-061, D-067, OQ-017, OQ-024, OQ-038

## Context

A citation must open the text the answer was based on (R-004), the index
must state its version (R-018), and the live version must be one that
passed the evals (D-060). The source material is this repository's
documents, the owner's other listed repositories, the profile, and the
site's pages. Almost every merge to `main` changes some document. An eval
run costs most of 1,000 units and about four fit in a day's development
share (D-061, D-048).

## Decision

One file in this folder, `sources/sources.yaml`, lists every source with
the exact commit it is read at, this repository included. The index is
built from that file and from nothing else. Moving a pin is a commit in
this folder, so it passes the gate and an eval run before it is deployed.

The entry for this repository names the paths it leaves out: the synthetic
sources and the profile, which are kinds of their own. A pinned commit
must be on the default branch of its repository; the source reader checks
it.

The pin is not the index's version. The version is computed from the
passages themselves, so a change to the profile or to how documents are
cut gives a new version with the pin unchanged (docs/design.md,
"Updating the index").

## Alternatives considered

- **Index `main` as it is at each commit.** Always current, but then every
  merge in any project changes what `ask-boris` answers from, so its eval
  set would have to run on every merge. That would use the whole
  development share and block other projects' runs, or else unmeasured
  material would go live.
- **Index `main` on a schedule.** D-061 has no scheduled eval runs, and the
  new material would be live before it was measured.
- **Fetch documents at request time.** Slow, and nothing about them would
  have been measured.

## Consequences

- Answers lag behind `main` until a pin is moved. The citation shows the
  version, so a reader can see it. Who moves the pin and how often is the
  owner's choice (OQ-038).
- This repository's documents are read from GitHub at the pinned commit,
  not from the working tree, so building the image, preparing an eval run
  and the tests that check the recorded index version need to reach
  GitHub, without a key and without GitHub's API.
- The site's pages still have no reader: how they map to files and
  addresses is open (OQ-017 (c)).

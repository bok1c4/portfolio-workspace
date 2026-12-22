# Status: site

- Last updated: 2026-12-22
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-06; last amended 2026-12-22, S-20 and S-21 |
| Design document | Approved 2026-12-06 |
| Code | An existing site is live at bok1c4.com from its own repository (D-037). Slice 1 merged in `bok1c4/prtf` (pull requests 24 to 36 on 2026-12-06, 38 and 39 on 2026-12-07) and live; only T-17 (uptime) is left, blocked on OQ-032 |
| Eval set and published result | None. The site has no AI feature; it publishes its own uptime and page scores instead (D-065) |
| Live deployment | Slice 1 live at bok1c4.com since 2026-12-06, deployed by its own workflow since 2026-12-07 |

## Now

The owner started the build of slice 1 in chat on 2026-12-06 ("start the site
build, slice 1"). Work happens in `bok1c4/prtf`, one pull request per task
of docs/design.md, tests first. Brief, spec and design are approved;
ADR-0006 supersedes ADR-0004. C-006 (read at version 0.6) and C-010 are
Active.

With `evals` and `ask-boris` also in build, three projects besides
`platform` are in the build phase, one more than D-022 allows; the owner
chose this (OQ-035, P-014).

## Spec amendment S-21, approved 2026-12-22

The system page becomes a blog article, projects are shown in the articles on
their topic, and an article says why `ask-boris` was retired. Built in
`bok1c4/prtf` pull request 74, open.

## Spec amendment S-20, approved 2026-12-22

A consulting site in English and Serbian with a blog, ten CVs and no "Ask"
page. Built in `bok1c4/prtf` pull request 74, which is open: until it is
merged, bok1c4.com still shows the site of S-19. P-024 and P-025 wait for
the coordinating session.

## Spec amendment S-2, approved 2026-12-07

Every project listed with its architecture; the hero first; Selected work
with four cards and a line for every other selected project; the CV one
page; "clean, precise, minimal" as checkable rules (R-070 to R-079, and
changes to R-001 to R-004, R-008, R-016 to R-018, R-025). Approved by the
owner in chat, with ADR-0007. Build tasks T-29 to T-35.

Waiting before parts of the build:
- T-33, rest: R-078 rules 4 and 5 (decoration, the shell's commands).

Done on 2026-12-09 in `bok1c4/prtf`: amendment S-16, the site reads C-006
1.1 (pull request 67, merged at the owner's word and live). `/privacy` and
the "Ask" page say, before any question, what ask-boris's question log keeps,
for how long and how to have a question deleted; the hero no longer says
nothing is kept. The log itself is ask-boris's to switch on.

Done on 2026-12-09 in `bok1c4/prtf`: amendment S-17, five CVs (pull request
66, merged at the owner's word and live). The AI and forward deployed one is
at `/resume`, the other four at `/resume/<name>`, and each is printed at build
to a one-page PDF; the build fails if one runs over. The hero and the page
title follow the AI CV, and the CVs' counts line is recounted at each build.

Done on 2026-12-09: T-28, the first monthly cost check (R-059), at the
owner's word ("run the T-28 cost check"). Vercel's usage page: the Hobby plan,
which has no billing cycle and no charge, no limit reached; Fast Data
Transfer 179.59 MB of 100 GB, Fast Origin Transfer 107.46 MB of 10 GB, CDN
requests 15,491 of 1,000,000; the site is built in GitHub Actions and
uploaded prebuilt. Deploys: at most 10 a day from 2026-12-06 to 2026-12-09,
under 30. CI: `bok1c4/prtf` is public, so its Actions minutes cost nothing.
No other provider: the fonts are in the repository since pull request 57.
Found during it: the timer (R-020) had stopped at 11:32 UTC, since T-29
made its script import a package its job does not install; fixed in pull
request 65, merged at the owner's word and live.

Done on 2026-12-09 in `bok1c4/prtf`: amendment S-15, the hero tells visitors
that the agent exists and links to `/ask`, and ask-boris's card links to it
(pull request 64, merged and live).

Done on 2026-12-09 in `bok1c4/prtf`, slice 3, started at the owner's word
("Start slice 3") and merged at it ("Merge all, in order"): T-23, the
client of C-006 against ask-boris's fake (pull request 59); T-24, the page's
state machine (60); T-25, the "Ask" page at `/ask` (61); T-26, example
questions, `ask` in the navigation and the demo link on ask-boris's page, as
S-13 places it (62); T-27, browser tests of privacy and timing (63). All live
on bok1c4.com, asking ask-boris's production service.

Done on 2026-12-09 in `bok1c4/prtf`: T-29, the other repositories fetched
at ask-boris's pins (pull request 55), and T-31, a page for each, as
amendment S-10 says (56); both merged and live, ten repositories, the four
C and C++ ones included. The fonts are kept in the repository, so a build
fetches none (57, merged). Amendment S-11 is built in pull request 58, merged and live: the
toy store gets its page once ask-boris pins it (P-022), and Insightify is
one project of three repositories; SnapSyncAi and Insightify's frontend
stay private and stay cards (OQ-059).

Done on 2026-12-07 in `bok1c4/prtf`: T-30, the project page layout
(pull request 40); T-32, the Tokos page (41); T-33 in part, the hero
first and every project in Work by category (42); the private-name
check on every built page (43); all merged and live. T-34, the CV on
one page with the owner's role line and the degree without dates: pull
request 44, merged.

Done on 2026-12-08 in `bok1c4/prtf`, merged and deployed: S-5, the site
and the CV aimed at systems and networking roles (pull request 45); S-6,
diagrams open full-window, to zoom and drag (pull request 46, task T-36).

## Next

- Done on 2026-12-07: the owner's setup (`docs/keys.md`) and T-04 with the
  timer of T-05, `bok1c4/prtf` pull request 38, merged. The site now
  deploys only from its own workflow: the first deploy (`2e21b88`)
  passed `test`, `verify` and `deploy`, Vercel shows it as made by the
  CLI, and no deploy came from Git. Every address answers as before, and
  the page-view counter still loads.
- Done on 2026-12-07: T-16, page scores (`bok1c4/prtf` pull request 39).
  Every production deploy is measured with Lighthouse and the scores
  are on `/projects/site`, kept on the branch `site-metrics`. First
  measurement: page speed 98 to 99, accessibility 100.
- T-17: uptime, blocked on OQ-032.
- Slice 2 (eval pages): the results branch `eval-results` exists now and
  the live build already reads its commit; the pages are not built yet.

Done on 2026-12-08: slice 2, the eval pages (T-18 to T-22, `bok1c4/prtf`
pull requests 47 to 51), merged and live. Waiting: S-7 (disclosures) for
the owner's approval and `ask-boris/evals/DISCLOSURES.md` from ask-boris
(P-021).

## How work lands in `bok1c4/prtf`

Each pull request is merged on its own, in order, only once its own
required checks (`test` and `Vercel`) have passed. A stack is never
merged from its top. Slice 1 broke this on 2026-12-06: pull requests 28
and 29 were refused while their Vercel build was still queued, and 34
because its one Vercel preview build had failed; all three reached
`main` through the later pull requests stacked on them. So those three
changes, 34 being the accessibility gate, never passed the required
Vercel check on their own commits. Their `test` runs had passed, and the
later commits that contain them passed both checks and are live. The
cause of 34's failed build is not known: its log needs the owner's
Vercel login, and the same code built in 35. The site repository's
`CLAUDE.md` gets the rule (`bok1c4/prtf` pull request 37).

## Blocked on

- Waiting times on C-006: settled by C-006 1.0, which the site agrees to
  by amendment S-14 (workspace pull request 312).
- C-014 has no file yet; it waits on what `ask-boris` needs (OQ-033).
- For building slice 2: the results root (OQ-017, SQ-019).
- The next monthly cost check (R-059), in January 2027.
- For R-027: how the uptime figure reaches the site (OQ-032).

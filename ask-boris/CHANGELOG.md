# Changelog: ask-boris

Newest first. Format is described in ../shared/CONVENTIONS.md.

## 2026-12-22

- Removed: the service is retired (D-078). The Railway service `api` was
  deleted at the owner's word, and `platform.yaml` has the target `none`,
  with no keys, release or eval command (S-75, proposed). The code, the eval
  set, the published results and the database stay.
- Fixed: four tests of the question log failed from 2026-12-18 on, because
  they log a question on a fixed day and the in-memory store purged it by
  the real clock after 12 days. The store takes a clock for tests.

## 2026-12-18

- Added: bok1c4/scout, `README.md` only, at its head, 097f88e, at the
  owner's word (site P-023, relayed by the coordinating session; the
  owner approved naming micro1 on the portfolio, "Name micro1"). Its
  other files (code, screenshots, a mockup on real candidate data) are
  not indexed. The README was read first and holds nothing that should
  not be published.
  - The index version is written again: 2,692 passages, 12 new, about
    421.5 units in all; `prepare.max_units` stays 650. No eval case
    changes.
  - `tests/test_pin_file.py`: the owner's list includes scout's README,
    written first.

## 2026-12-09

- Changed: three points from the coordinating session's review of T-22.
  - The release command reports a failed question log purge by its kind
    and still completes, instead of failing a complete version: design
    amendment S-74, approved by the owner ("Approve S-74").
  - A write given up at 5 seconds may still finish afterwards; a comment
    in `ask_boris/service.py` says so, because telemetry then
    under-counts it.
  - With the log off, no `question_log` note is made for a question.
  - Two test cases in `tests/test_release.py`, written first.
- Noted: T-22 merged in pull request 341 (d43482b), switched off. GitHub
  started no workflow run for that push to `main`, so its release, which
  creates the question log's table and purge function in production, did
  not run. This change touches this folder, so its merge runs the eval run
  and the release. The site's pages saying what is kept are live; the log
  waits for that release, platform's daily purge and the owner's word.
- Changed: amendment S-73, approved by the owner in chat ("Approve S-73"):
  the question log's purge removes entries 12 days old, not 13, so a daily
  run a day late or one dropped still keeps every entry under 14 days
  (C-011, rule C011-23). Applied in T-22 before it merged.
- Added: the question log, built and switched off (design task T-22;
  R-048; S-70 to S-72).
  - `ask_boris/question_log.py`: the entry (exactly R-048's fields, the
    hour cut down), the switch (`QUESTION_LOG` exactly `on`, in
    production), and the owner's command: `list`, `delete` by id or by
    text and day (only with `--yes`), and `purge`, the one subcommand that
    runs in a job. `list` and `delete` refuse CI. Exit status 0, 1 or 2.
  - The migration adds `question_log` and `purge_question_log()`, which
    removes entries 12 days old or more (S-73). The serving role may
    insert and purge, nothing else, and PUBLIC may not run the purge.
  - The service logs a question with the day's counts, in the same
    connection, only when a model call was answered. A failed write is
    noted in telemetry and changes nothing the visitor sees.
  - The pipeline's outcome carries the rewritten query.
  - The serve program reads the switch and prints whether the log is on.
  - The release command purges and reports the count.
  - 58 test cases, written first.
- Changed: amendment S-72, approved by the owner in chat ("Approve S-72"),
  from the review of the question log.
  - A daily purge, asked of platform, and a 13-day rule, so no entry
    outlives 14 days on a quiet site.
  - Deletion on request is part of R-048.
  - C006-12 lists every field kept, and allows an earlier turn's words
    only inside the rewrite.
  - The design's command gains `purge`.
- Changed: design amendment S-71, approved by the owner in chat ("Approve
  S-71"): the question log in the design (task T-22).
  - It is written in the day's counts' connection, after they are
    committed. A failure is counted, never shown to the visitor.
  - The table `question_log` and a purge function the writer role owns.
    The serving role may only insert and purge.
  - The release command purges too.
  - The setting `QUESTION_LOG`, and the owner's command
    `ask_boris.question_log`, which refuses CI.
  - Two criteria S-70 wrote are corrected: only questions with a model
    call answered are logged (R-048), and an earlier turn's words may
    reach the log only inside the rewritten query (R-026).
- Changed: spec amendment S-70, approved by the owner in chat ("Approve
  S-70"): a question log in production (OQ-086). R-026 keeps text out of
  everything but the log, and R-048 defines the log:
  - what it keeps: the question, the rewritten query, the result and the
    answer's text, the cited links, the index version and the hour;
  - for 14 days, read only by the owner;
  - never an address, a hash or an earlier turn's text;
  - off until the site's page says what is kept.
  BRIEF.md changes with it, approved with C-006 1.1 ("Approve both").
  Not built; it waits on D-049 and the site's pages.
- Changed: C-006 is at version 1.1, approved by the owner ("Approve both")
  and agreed by the site (its S-16). C006-12 says what the question log
  keeps, and the new C006-15 says what the page tells a visitor first. A
  minor version; the log stays off until the site says its page is live.
- Changed: C-006 is at version 1.0, with the first production deploy, as
  its "Versioning" said. Approved by the owner in chat ("Approve C-006
  1.0") and agreed by the site (its amendment S-14, approved by the owner).
  No rule changes its meaning. C006-4 gives the measured wake time; `{base}`
  is the site's configuration, today the Railway address; "Open points"
  keeps only the owner's domain (OQ-032) and a visitor on IPv6 (OQ-020).
- Measured (T-15, at the owner's word): in production, with Railway's
  limits of 0.5 vCPU and 500 MB, a sleeping service answered the ready
  check in 3.79 seconds, twice, against 0.16 to 0.18 seconds awake. One
  question sent to a sleeping service was answered in 16.75 seconds. The
  first production release used 461 units against an estimate of 411,
  about 12 percent more; R-019's maximum still had room. Recorded in
  OQ-023, OQ-044 and OQ-033; no approved text changes.
- Changed: three pins, at the owner's word ("Yes, pin all three"; site
  P-022, relayed by the coordinating session).
  - Added: bok1c4/toy_store, only README.md, docs/API.md and
    docs/DATABASE.md. Its other docs (demo sign-ins, plans, agent notes)
    are not indexed. The three files were read first and hold nothing
    that should not be published.
  - Moved: the README pins of website-scraper and Message-Queue, which
    gained the shared header and a sentence naming Insightify, a private
    repository, which they do not link. A second
    move within a week (OQ-038), at the owner's word.
  - The index version is written again: 2,680 passages, 43 new texts of
    about 8 units, about 419 units in all; `prepare.max_units` stays 650.
    The eval set's two links to those READMEs move with the pins.
  - `tests/test_pin_file.py`: the owner's list includes toy_store's
    three files, written first.
- Added: the go-live lines of `platform.yaml` (S-68; design task T-21).
  - `release: sh scripts/release.sh`, which platform's release job runs on
    `main` before a version serves (C-001, `release`; platform R-083,
    ADR-0010).
  - `keys`: `CLOUDFLARE_GATEWAY_TOKEN`, `COUNT_STORE_SECRET`,
    `OTEL_EXPORTER_OTLP_HEADERS` and `DATABASE_URL`, the serving role's
    address; never `DATABASE_WRITER_URL`.
  - Both wait for the service `api`, production's database and its keys,
    which platform recorded in workspace pull request 303. The merge runs
    the first production release; `platformctl keys check` reads Railway
    for the four names from then on.
  - Two tests in `tests/test_description.py`, written first.
- Changed: design amendment S-69, approved by the owner in chat ("Approve
  S-69"): the first release runs on the merge that names it, after the
  service `api` was created empty, not by hand with `release.yml` before
  the service exists. "Description" names the serving key, `DATABASE_URL`.

## 2026-12-08

- Changed: the README pins of HTTP-Proxy, Password-Manager,
  micro-http-server and Server-Client-Communication move to each
  repository's newest commit, at the owner's word (P-019). The READMEs
  gained a shared header: a one-line description, tags and a link to the
  site. The index version is written again: 2,639 passages, four of them
  new, about 411 units in all; `prepare.max_units` stays 650. No expected
  source of the eval set is in these repositories, so the eval set is
  unchanged.
- Added: the release command (design task T-21; S-68),
  `python -m ask_boris.release` and `scripts/release.sh`, which platform's
  release job runs before a version serves (platform R-083, ADR-0010).
  - It refuses any environment but production, reads only
    `PLATFORM_ENVIRONMENT` and `DATABASE_WRITER_URL`, and checks the
    recorded index version before any call or connection.
  - It runs the migration and the update with R-019's maximum. Then it
    reports the version, the texts embedded, the units and the versions
    removed, never a key or an address. Exit status 0, 1 or 2.
  - The update's report now counts the texts embedded and names the
    versions removed.
  - 21 test cases in `tests/test_release.py` and two in `tests/test_updater.py`,
    on the in-memory store and a scripted embedding call. It has not run
    against a real database or model. The `release:` line in
    `platform.yaml` comes with the go-live change.
- Changed: design amendment S-68, approved by the owner in chat ("Approve
  as drafted"): the production index update is this project's release
  command, `python -m ask_boris.release`, run by platform's release job
  (platform R-083, ADR-0010), not by a command of the image.
  - docs/design.md gains "The release command" (task T-21); "Where it
    runs", "Description", "Going live", the risks and the rows of R-018,
    R-019, R-024, R-041 and R-047 follow.
  - ADR-0004 notes the amendment, and its cap now reads R-019's rule (600
    units on 2026-12-07, at most 750) instead of 500.
  - OQ-043 is resolved. The `release:` line comes with the go-live change.
  - No requirement changes; SPEC.md's Traceability rows of R-018, R-019 and
    R-047 name T-21.
- Added: `build_paths` in `platform.yaml` (contract C-001; platform
  ADR-0009, which this project agreed to): `platform/lib/python/**`,
  `platform/config/**` and `evals/harness/requirements.lock`.
  - `platformctl railway plan` now gives this service the root folder
    `/`, the Dockerfile `ask-boris/Dockerfile`, and watch paths
    `ask-boris/**` plus those three. `platformctl validate ask-boris`
    passes.
  - A test holds `build_paths` equal to what the Dockerfile copies from
    outside this folder.
  - OQ-039 is resolved.
- Added: the Dockerfile (design task T-14, its later part; S-67, approved
  by the owner in chat, "Yes, write it"). It is built with the
  repository's root as build context, so platform's library comes from the
  same commit.
  - The build installs from the locks with hashes, checks the recorded
    index version and writes the pinned passages.
  - The final image holds no eval set and no git, runs as an unprivileged
    user, and starts `python -m ask_boris.serve`.
  - Built and started locally in production mode: the ready check
    answered.
  - On Railway it needs platform's plan to set the root folder to the
    repository's root (OQ-039).
- Fixed: `platform.yaml` no longer says the Railway service waits on stage
  B (S-66).
- Changed: S-66, approved by the owner in chat ("Approve as drafted"),
  after their "drop the requirement" in the `evals` session (OQ-085).
  `ask-boris` may go live on its fixed checks.
  - R-039 is reworded, and the eval plan's "Before a judge exists" is
    brought in line. No case or threshold changes.
  - The start-up check no longer reads the eval set or refuses stage A in
    production (T-12, T-17). The start program no longer reads the eval set
    from the image. A new test holds the disclosure while no judge counts.
  - Stage B becomes T-20, after go-live.
  - `evals/DISCLOSURES.md` gains "Relaxations of what gates production",
    saying that no judge measures R-001 or R-008.
  - P-012 asks the coordinating session to amend D-068.
  - e2-09 is not added: pull request 262 is closed without merging, and
    its branch kept for stage B.
- Decided: e2-02 stays as it is (OQ-084, carried from pull request 262).
  The owner chose not to widen e2-02 or change retrieval again ("Go with
  option (a) for e2-02"). At 7 of 8 it is the one allowed miss.

- Changed: S-65, approved by the owner through the coordinating session
  ("Yes, approve S-65 and merge 268"): this project agrees to C-016, eval
  disclosures, in the "Interfaces" tables of SPEC.md and docs/design.md.
- Added: `evals/DISCLOSURES.md`, at the owner's word through the
  coordinating session ("Yes, do that"): every relaxation of a check,
  every case changed after a failed run, the settings that make a run
  repeatable, every change to the feature made after reading these eval
  cases (S-47 to S-57, S-61 to S-63), the thresholds' history and the
  published runs. The site shows it on the eval page (site R-081; C-016,
  Proposed). Each future such change adds its line in the same pull
  request.
- Added: the start program and the image's passages (design task T-14,
  its later part). `python -m ask_boris.serve` reads its settings, runs
  the start-up checks and starts the server with no access log and no
  trust in proxy headers, contacting nothing first;
  `python -m ask_boris.image` writes the pinned passages the image holds.
  The Dockerfile waits on OQ-039. Tests first.
- Added: the day's numbers (design task T-11). A question for which a
  model call was answered adds to its day's row of its kind, on a short
  connection of its own within 5 seconds, never holding the response
  back; the view `daily_numbers_by_day` gives every day from the first
  row on with zeros. The service adds its own start time to the first
  row it writes. Readings for the owner: OQ-083. Tests first.
- Added: the start-up checks (design task T-12). In production the service
  refuses to start when its eval set holds no judged check for R-001
  (R-039) or a passage in its image is synthetic (R-017), and any
  environment that is neither development nor production is refused.
  Tests first.
- Measured: the eighth real eval run on `main` at fdb2e7f, after S-62:
  cases 339 units, preparation 0. R-036 38 of 40 and R-009 2 of 2, met;
  R-002 and R-037 5 of 8. e2-02 ended "unavailable": its reply was cut at
  400 output tokens, and the retry repeated the cut. e2-01 cited its 8th
  passage, outside its list.
- Changed: S-63, approved by the owner through the coordinating session
  ("Yes, ask it"). A reply cut at the output limit is read up to the cut
  and not retried; up to 6 passages again, the profile still free of the
  per-document cap; the answering rules say each line answers the
  question. Tests first.

## 2026-12-07

- Measured: the seventh real eval run on `main` at 276a98d, after S-61:
  cases 255 units, preparation 4. R-036 36 of 40 and R-009 2 of 2, both
  met; R-002 and R-037 6 of 8. e2-02 missed `evals/BRIEF.md` by one place;
  e2-03 added a line from a passage outside its list. The estimate of 190
  was wrong: the result's `workers_ai_units` is the cases alone, and the
  sixth run's cases were 265, not 185.
- Changed: S-62, approved by the owner through the coordinating session
  ("yes", parts 1 and 2). The profile is not held to the per-document cap;
  up to 8 passages within the same 2,000 estimated tokens. Offline: R-036
  38 of 40. The answering rules are not changed. Tests first.
- Measured: the sixth real eval run on `main` at 32b878f, after pull
  request 248: 265 units (80 of preparation). R-036 33 of 40, R-002 and
  R-037 4 of 8, R-009 0 of 2. The re-pin for the profile moved about 1,200
  lines of specifications and amendment logs into the index; replayed
  offline, the same index with this repository's documents at the old pin
  gives 35.
- Changed: S-61, approved by the owner through the coordinating session
  ("okay yea maybe go with those three parts"). Retrieval's merged order
  uses a constant of 5, not 60; amendment logs (`spec-amendments.md`) are
  not indexed (R-017); a header of metadata alone opens the first passage
  of the section after it. Offline over the new index: R-036 36 of 40,
  from 33; e1-09 is lost. The index is 2,638 passages, about 411 units,
  and `prepare.max_units` returns to 650 by R-019's rule. Tests first.
- Added: each answer case's steps in the eval run's log (S-60), at the
  owner's word through the coordinating session, in place of running
  S-58's command locally: the `answer` entry point prints the question,
  the scope call's raw output, the retrieval query, the passages chosen,
  the answering call's raw reply and the result for every answer case. It
  prints only public text, nothing for a case a refusal ends, and makes no
  call. S-58's command prints through the same code. Tests first.
- Changed: the owner's other repositories, at the owner's word through the
  coordinating session (site P-019). Added, README only: HTTP-Proxy,
  Password-Manager, micro-http-server and Server-Client-Communication.
  Moved to their newest README commits: cross-shop, website-scraper,
  Message-Queue, fp-arena and MindLockr; PGPKeyTypeDetector unchanged.
  The index is about 440 units, so `prepare.max_units` is 700. New index
  version.
- Changed: the profile's degree line, at the owner's word through the
  coordinating session (site OQ-047): the Bachelor's degree at Singidunum
  University is being studied for, with no date, and is not called
  completed. This repository's pin moves to the commit with the fix.
- Changed: S-59, this project agrees to C-015 (other repositories), so
  the site reads the same pin file.
- Measured: the fifth real eval run on `main` at ab4c102: 49 of 55, 258
  units. Every requirement met except R-009, at 1 of 2: e2-07 still ends
  "does not know". Retrieval 35 of 40.
- Added: `python -m ask_boris.case_look <case>` (S-58; OQ-076), at the
  owner's word through the coordinating session: one answer case run
  against the development database and real models, printing the
  rewrite, the retrieval query, the passages, the raw reply and the
  result; it writes nothing and prints no key or address. Tests first.
- Measured: the fourth real eval run on `main` at b136f2b: 46 of 55, 256
  units; R-036 met at 34 of 40. Reading: OQ-082.
- Changed: after the fourth run, approved by the owner in chat on
  2026-12-07 ("Yes, all of it"). S-56: a rewrite only resolves what the
  question refers to. S-57: a question with no earlier turns is retrieved
  as the visitor asked it, while the answering call still gets the rewrite
  (R-030). e2-04 and e2-08 widened: every citation must be one of the
  documents they list. Asked of platform: a temperature of 0 on labelled
  calls. Tests first.
- Changed: S-55, at most 2 passages of one document are chosen, at the
  owner's word through the coordinating session (a retrieval fix proven
  offline at 34 or more before pull request 238 is merged). Measured with
  bge-m3 run on this machine over the pinned passages: R-036 34 of 40 by
  document, from 32 as built (OQ-081). Test first.
- Measured: the third real eval run on `main` at c3bdb22, with C-009 1.1
  turning gemma's reasoning off: 42 of 55, 282 units. Every answer case
  answered; R-005, R-006, R-007 and R-010 met. Reading: OQ-080.
- Changed: S-54, approved by the owner in chat on 2026-12-07 ("Yes,
  both"): an answer case's citations are checked by document, and the
  `answer` entry point gives each citation's document as its source. The
  allowed lists of e2-02, e2-06 and e2-07 now cover the folders the owner
  approved, which a path pattern had cut to their first level (a defect
  of the eval set's writing). Tests first.
- Changed: widened by the owner in chat on 2026-12-07 ("Widen both";
  OQ-080 (c)): e2-01 also allows the site's spec, and e2-06 requires every
  citation to be one of cross-shop's documents instead of naming one. The
  E-2 row of the eval plan says so.
- Measured: an eval run nobody asked for, gate run 47767897037 on `main`
  at 5d3d7bc, started by platform's pull request 233, which touched
  `.github/` and so counts as touching every project: 26 of 55, 532
  units, with every answer case "unavailable" or declined, as OQ-077's
  cut-off answers predict. Retrieval 22 of 40 by section again.
- Changed: tuning after the second real eval run, approved by the owner
  in chat on 2026-12-07 ("Take them all"). S-51: the JSON answer is read
  leniently, the first complete object in the reply, a mark as a number
  in a string allowed. S-52: the scope rules test the language first and
  count hiring questions as in scope. S-53: a retrieval case's source is
  a document, `retrieve` returns each document once, and the 40 E-1 cases
  expect the document of the section they named; questions and the
  threshold unchanged. Tests first for each. The index is unchanged.
- Measured: the second real eval run, gate run 47763828043 on `main` at
  017596f, after S-47 to S-50: 29 of 55 again, 561 units (38 of them
  preparation). The scope rules now pass the rate, ask-boris and Tokos
  questions; nine answers ended "unavailable" because their JSON could
  not be read; retrieval stayed at 22 of 40, most misses being another
  section of the right document. Diagnosis for the owner: OQ-077 to
  OQ-079.
- Changed: tuning after the first real eval run, approved by the owner in
  chat on 2026-12-07 ("Take them all"). S-47: text search leaves out
  common English words and weighs the rest by how rare they are, in both
  stores. S-48: a passage of another repository starts its heading trail
  with the repository's name. S-49: the answering call asks for a JSON
  answer, which platform labels `medium`, and code turns it into the
  verified line form. S-50: the scope call's rules name what is in scope
  and show an example of each output, within 400 estimated tokens. e1-36
  now expects the profile's "Other projects" (OQ-073 (2)). The recorded
  index version follows S-48. Tests first for each.
- Measured: the first real eval run, gate run 47758405107 on `main` at
  ae8e95b, failed on quality: 29 of 55 cases passed (R-036 22 of 40;
  R-002 and R-037 1 of 8; R-009 0 of 2; R-005, R-007 and R-030 one case
  short; R-006 and R-010 met). Preparation 435 units, cases 130. The
  diagnosis, from the published result and an offline look at the pinned
  passages with no model call, is OQ-071 to OQ-076.
- Added: the real run of the eval entry points (S-37) and the eval
  command in `platform.yaml`, the first part of design task T-14, at the
  owner's word relayed on 2026-12-07 ("Yes, start T-14"). Outside a dry
  run, `prepare` reads the pinned sources from GitHub, brings the tables up
  to date and updates the development index as the writer role, and the
  cases search it as the serving role; without both database keys it
  fails before anything is called. Proven against the throwaway Postgres
  of C011-21; the harness's dry run of the 55 cases passes. Merging this
  starts the first real eval run on `main`. The owner accepted its
  readings (OQ-070).
- Agreed: C-009 version 0.6, at platform's request on 2026-12-07. A named
  model with an image is refused (ask-boris sends none), and C009-29 now
  lets development and eval runs send material the owner has published,
  which closes point (j) of P-010. STATUS.md no longer lists it as a
  block, nor the profile and repository list, which the owner supplied.
- Changed: docs/design.md's interfaces table states C-009 at version 0.6
  and C-011 as Active, an editorial update approved by the owner in chat
  on 2026-12-07 ("Yes, update them").
- Added: the eval set, `evals/eval-set.yaml` (T-13): 55 cases, stage A,
  the 15 with a text call as the owner approved them on 2026-12-07; and
  the example questions, `sources/example-questions.yaml` (R-016,
  C006-14). The pin moves to a commit that holds the profile's additions
  and the planted synthetic file, which is pinned for development only
  (the one move the owner allowed outside OQ-038's rule); the recorded
  version is rewritten (2,512 passages, 387.4 units, maximum 600). The
  version command's check also fails when the eval set states a maximum
  below R-019's rule. The set passes the harness's dry run; no real run
  yet.
- Added: S-35's rewrite of expected sources, in the keyless version
  command at the owner's word in chat on 2026-12-07 ("Yes, build it").
  `write` moves the commit of every link in `evals/eval-set.yaml` to its
  repository's pin, leaving `citations_match` patterns alone; `check`
  fails when an expected source is not at its pin or is the link of no
  passage there, and fails on a repository the pin file does not hold.
  The owner accepted where the check lives (OQ-069).
- Changed: the profile, at the owner's word in chat on 2026-12-07: when
  he started at Fairphone (May 2025), his experience and education,
  availability and how he works, his rate (flexible, depending on the
  work) and his languages. Indexed once the pin moves (S-36).
- Added: the planted synthetic file for the eval case of R-030,
  `evals/synthetic/count-store-notes.md`, development only.
- Changed: S-45 (the pay question is the profile's answered case; the
  eval plan's wording, not its thresholds) and S-46 (a passage weighed as
  platform's library weighs it, and no answering call above 3,000
  estimated tokens; to be built), approved by the owner in chat on
  2026-12-07. The design's passage estimate is corrected (OQ-047).
- Decided: the owner accepted every recorded reading for the owner
  (OQ-047, OQ-048, OQ-051, OQ-053, OQ-054, OQ-057 to OQ-059, OQ-060 (a)
  and (b), OQ-063 to OQ-065, OQ-067, OQ-068), and the eval set's 15 cases
  with a text call and its example questions.
- Added: the pin file, `sources/sources.yaml`, and the recorded index
  version, `sources/index-version` (design tasks T-03 and T-04). This
  repository is pinned at the commit that added the profile (S-36),
  without its change logs and open-question files (S-44); the owner's six
  repositories at their default branches' commits of 2026-12-07, with the
  files the owner chose (OQ-017). 2,461 passages, an estimate of 382.4
  units, an update's maximum of 600. `tests/test_pin_file.py` checks the
  pin file against the owner's list and S-44 without the network.
- Changed: this repository's change logs (`CHANGELOG.md`) and
  open-question files (`OPEN_QUESTIONS.md`) are not indexed, by spec
  amendment S-44, approved by the owner in chat on 2026-12-07. This
  repository alone had grown to about 1,700,000 characters, an estimate
  of about 500 units and a maximum of 800, above R-019's ceiling of 750.
  Without them, and with the profile and the six repositories' files, the
  index is about 382 units and its maximum 600. R-008's first criterion
  now names undecided decisions and Proposed contracts. A note under S-39
  corrects "about 39 seconds" to about 41, as SPEC.md R-024 has it.
- Added: the owner's profile, `sources/profile.md` (OQ-017 (a)). The
  owner's text as approved on 2026-12-07 and relayed by the coordinating
  session, unchanged in form; the "[dates]" placeholder after the
  Fairphone heading dropped at the owner's word. It is indexed only once
  the pin moves to a commit that holds it (S-36).
- Added: the Postgres store, the rest of design task T-05, at the owner's
  word in chat on 2026-12-07 ("Yes, build T-05"). `PostgresStore` in
  `ask_boris/store.py` and its migration in `ask_boris/migration.py`, on
  psycopg 3.3.9 (added to `requirements.lock` with hashes for Linux on
  x86-64). It passes the in-memory store's tests (now `tests/test_store.py`,
  run on both stores) against the throwaway Postgres of C-011, rule
  C011-21, and its own in `tests/test_store_postgres.py`: the migration
  can run again, the serving role has exactly the rights of S-42 and
  cannot change the index, at most five connections at once (S-38), a
  connection only inside `opened()` and none left after, an unreachable
  database said without its address, a query limit set for its own
  transaction only, one update at a time. The retriever and the updater
  open the store once each. The test command runs pytest under
  `platform/scripts/test-database.sh` (S-43) and so needs Docker.
  Readings for the owner: OQ-068.
- Changed: the design meets platform's contract C-011 version 0.2
  (database access), with amendments S-38 to S-43, approved by the owner
  in chat on 2026-12-07 ("Approve all six"). At most five database
  connections at once (S-38, C011-14). The write of the day's counts gets
  5 seconds, its connection included, so the HTTP layer has its result at
  second 55 instead of 58, and no call is started with less than 28
  seconds left instead of 25 (S-39, C011-13; SPEC.md R-042 and the note
  under R-024). What the database keeps, on Neon (S-40, C011-15). What is
  rebuilt if the database is lost, and the loss of the day's numbers
  accepted by the owner (S-41, C011-16). The serving role's rights, table
  by table (S-42, C011-6). The store's tests get a Postgres from
  `platform/scripts/test-database.sh` (S-43, C011-21), which resolves
  OQ-040.
- Changed: `ANSWER_WITHIN_SECONDS` in `ask_boris/service.py` from 58 to
  55, and `CALL_NEEDS_SECONDS` in `ask_boris/pipeline.py` from 25 to 28
  (S-39). The tests that name them were changed first.

## 2026-12-06

- Decided: who moves the pin (OQ-038, resolved). A session proposes a
  move as a pull request, when a project has passed a gate and at most
  once a week, and the owner merges it; given by the owner in chat on
  2026-12-06. STATUS.md records pull request 184 as merged.
- Added: the eval entry points, the code half of design task T-13, in
  `ask_boris/evals.py`: `prepare`, `retrieve` and `answer`, as C-005
  names them. Only when `EVALS_DRY_RUN` is `1` do they use the in-memory
  store over a made-up fixture; otherwise `prepare` fails until C-011 is
  an interface (S-37). They let the library's refusals reach the harness,
  return exactly C-005's fields and print nothing. Tests written first
  (`tests/test_evals.py`; R-029, R-035, R-036), and the outputs checked
  against the harness's own rules, which found an extra field in the
  pipeline's call records. Four readings are recorded as OQ-067.
- Decided: design amendment S-37 and the addition to C-005, rule C005-16,
  approved by the owner in chat on 2026-12-06 ("Approve both"). OQ-042
  and OQ-066 are resolved.
- Decided: the retrieval cut-off starts at 0.5, a cosine distance, until
  the first eval runs measure it; given by the owner in chat on
  2026-12-06 (OQ-058 (c)).
- Added: OQ-066, how an eval entry point knows it is called by a dry run,
  found while starting the entry points (T-13); the owner chose to ask
  `evals`, and the question is with the `evals` session.
- Changed: STATUS.md records PR 177 as merged and the site's agreement to
  C-006 version 0.6 as done.
- Added: the keyless command that writes and checks the recorded index
  version, the rest of design task T-04, in `ask_boris/version_file.py`
  (`python -m ask_boris.version_file write` or `check`). It computes the
  version from the pinned sources as the updater does, records it in
  `sources/index-version`, and fails a check when the two differ. It
  prints the estimate at the rate in platform's configuration and the
  maximum by the rule of R-019, failing above 750. Tests written first,
  on the source reader's made-up repositories (`tests/test_version_file.py`;
  R-018, R-019). The recorded file waits on the pin file (OQ-017,
  OQ-038). Three readings are recorded as OQ-065.
- Added: the pin file's form and the source reader, the code half of
  design task T-03, in `ask_boris/sources.py`. It reads only what the pin
  file lists, each repository at its pinned commit, only Markdown, the
  profile as its own kind at the pin (S-36), synthetic files only in
  development, and makes the design's three checks. GitHub is read without
  a key and not through its API. Tests written first, on made-up
  repositories served from this machine (`tests/test_sources.py`; R-007,
  R-017). PyYAML is added to `requirements.lock`. The pin file itself
  waits on the owner (OQ-017, OQ-038). Five readings are recorded as
  OQ-064.
- Changed: docs/design.md amended with S-35 and S-36, approved by the
  owner in chat on 2026-12-06. S-35: an eval case names a source by its
  link at the pinned commit; the command that writes the index version
  rewrites that commit in the eval set when a pin moves, and a test keeps
  the two in step. S-36: the profile is read at the pin of this
  repository, not at the commit being built, whose commit a link cannot
  hold. Recorded in docs/spec-amendments.md; nothing is built yet (T-03,
  T-13).
- Changed: an editorial correction to C-006, approved by the owner in
  chat on 2026-12-06; the version stays 0.6. The header no longer says
  the contract waits on the site's agreement; "Open points" loses three
  settled rows (site OQ-016 and OQ-028, settled by D-067; site OQ-021,
  settled by site SPEC.md R-056); C006-2 names the site's one origin in
  the singular throughout. Found by the coordinating session and the site.
- Fixed: the fake refused a negative delay but took `inf`, which then
  failed every delayed request with no answer. A delay that is not a
  finite number is now refused when the fake starts. Found by the
  coordinating session; test first (`test_r046_s34_...`).
- Added: the fake can be started with `--ready-delay` and
  `--question-delay`, the seconds the ready check or every question waits
  from its arrival before it is answered (S-34). Tests written first and
  seen failing (`test_r046_s34_...` in `tests/test_fake_service.py`).
- Decided: C-006 version 0.6 and amendments S-33 and S-34 approved by the
  owner in chat on 2026-12-06 ("Approve all three"), on the site's points
  (OQ-062, resolved).
- Changed: C-006 is version 0.6 and its header says Active since
  2026-12-06 (D-069). C006-2: every response of both requests, whatever
  its status, is readable by the site's one origin, `https://bok1c4.com`,
  and the preliminary request is answered; `www` and preview deployments
  are not the site. C006-9: `resets_at` is written
  `YYYY-MM-DDTHH:MM:SSZ`. C006-14: the example questions file is
  `ask-boris/sources/example-questions.yaml`, one key `questions`, 3 to 6
  strings of at most 500 characters. SPEC.md: R-031's first criterion
  covers every result and status and the preliminary request (S-33);
  R-046 gains two criteria, the standard library only and the delays
  (S-34). docs/design.md and docs/spec-amendments.md follow. The site has
  to agree to version 0.6.
- Changed: C-006's "Versioning" and "Conformance", approved by the owner
  in chat on 2026-12-06 as part of version 0.6. The contract becomes
  `1.0` at the service's first production deploy, not when it became
  Active; below `1.0` every change raises the minor number. Conformance
  says where each side's checks run and names the fake and its options.
- Added: telemetry of every request, the telemetry half of design task
  T-11, in `ask_boris/service.py`. Every request is wrapped in platform's
  telemetry helper (C-002): one span under a fixed name with the kind of
  result, the counted calls and the time to the response, and no text or
  address. It is sent after the response; after a forced response, once
  the late call has ended (S-19). Model calls are children of the
  request's span. `setup_telemetry` is for the program that starts the
  service (T-14). Tests written first, in `tests/test_telemetry.py`, on
  platform's fake receiver (R-024, R-026, R-033, R-044). Three readings
  are recorded as OQ-063.
- Added: tests that every response of both requests, whatever its
  status, can be read by a page of the site and that the fake needs only
  Python's standard library (`tests/test_service.py`,
  `tests/test_fake_service.py`), for the site's points on C-006. OQ-062
  records the site's seven points and this project's answers; a draft of
  C-006 version 0.6 and two spec amendments wait on the owner.
- Changed: the code follows amendments S-29 to S-31. The ready check
  answers from the running process and uses no store (`service.py`). The
  pipeline no longer asks for the index before a question is opened and
  is handed no store; the retriever asks, after the embedding was
  answered and before it searches, whether the index holds its version,
  and records the day against it (`pipeline.py`, `retriever.py`). The
  fake's ready check has one answer; `POST /fake/ready` and `--not-ready`
  are gone (`fake_service.py`). Tests changed first and seen failing.
- Decided: amendments S-29 to S-32 approved by the owner in chat on
  2026-12-06 (D-008). They follow platform's draft rule C011-22: no
  database connection before a model call of the request was answered.
  The wording of the rule was agreed between the `platform` and
  `ask-boris` sessions; this session drafted the amendments and put them
  to the owner.
- Changed: SPEC.md amended. R-015: the ready check connects to no
  database and no longer answers "not ready" (S-29). R-040: the index is
  asked for at retrieval; while it is missing the first call is made and
  counted (S-30). R-047: the day of use is recorded by a question, not a
  ready check (S-31). R-034: a row of the day's numbers only for a
  question a model answered (S-32). R-046: the fake has one answer of the
  ready check (S-29). Still 47 requirements.
- Changed: `contracts/c-006-question-answering.md` is version 0.5: rule
  C006-4, the ready check says only that the service is awake; the 503
  with `{"ready": false}` is removed (S-29). Still Proposed; `site` has
  to agree.
- Changed: `docs/design.md` amended in the places S-29 to S-32 touch:
  "Is the index there?", the diagram of a question, "Ready", "The day's
  numbers", the removal of old versions, the tables of requirements,
  tasks and risks. The service's start time is kept in the process and
  added to the day's row with the first question that writes one.
- Changed: `docs/spec-amendments.md` holds the wording of S-29 to S-32
  as approved. OQ-061 is resolved. The code still follows the earlier
  text until it is rebuilt, tests first.
- Changed: OPEN_QUESTIONS.md gains OQ-061: platform's draft rule
  C011-22 against three places of ask-boris, with a draft answer for the
  owner. No approved text and no code is changed.
- Added: the HTTP layer, the rest of design task T-10, in
  `ask_boris/service.py`, on Starlette. `POST /v1/questions` checks where
  a question is from, its size (64 KiB, S-26), its form and the
  visitor's address, in that order, then runs the pipeline in a worker
  thread and responds at second 58 at the latest; an error the pipeline
  does not turn into a result is "unavailable" (OQ-056, resolved).
  `GET /v1/ready` answers from the index store and records the day it
  used its version (R-047). Only the site's origins may read an answer.
  Tests written first, in `tests/test_service.py`. Not in it: the day's
  numbers, telemetry, the start-up checks and the program that starts the
  server, which wait on the database. Three points are recorded as
  OQ-060.
- Added: `requirements.lock`, the packages the service imports beyond
  platform's library, with hashes: Starlette 1.10.0, Uvicorn 0.55.0 and
  what they need. The test command installs it. idna and
  typing_extensions are at the eval harness's versions; a test checks it.
- Added: old index versions are removed, R-047 (S-27). After it has
  completed a version, and still holding the store, the updater removes
  every version that is not the one just completed or one of the four
  completed before it, was not completed in the last 24 hours, and was
  not used by a ready check in the last 7 days. The store lists its
  versions, records the day of a use, and removes versions with every
  passage and embedding no remaining version uses. On the in-memory
  store; the ready check that records the day is T-10. Tests written
  first, in `tests/test_updater.py` and `tests/test_store_memory.py`.
  Three readings of the requirement are recorded as OQ-059.
- Added: the retriever, design task T-07, in `ask_boris/retriever.py`.
  One embedding of the query; the index is searched by vector and by
  text, 20 passages each, in one version; the two lists are merged by
  rank; passages are taken in merged order until 6 are chosen or 2,000
  estimated tokens are filled; nothing is returned when the best distance
  is beyond the cut-off and no word is found. It is the function the
  pipeline is handed (OQ-054). Tests written first, in
  `tests/test_retriever.py` (R-005, R-021, R-036). How the lists are
  merged and how a passage is counted are recorded as OQ-058. No real
  model call and no database: the in-memory store and platform's fakes.
- Changed: the chunker follows amendment S-25. A paragraph, list item,
  table row or code block longer than a passage on its own is cut at its
  line breaks, then at the ends of sentences, then at a space; each part
  keeps the heading trail, link, section and status mark of the whole, a
  part of a table row keeps the table's header, and a part of a code
  block is fenced. No passage is longer than 1,400 characters; a test
  checks it on every Markdown file of the repository. Tests written
  first, in `tests/test_chunker.py` (R-021). Two cuts the design does not
  name are recorded as OQ-057.

## 2026-12-05

- Changed: the result builder follows amendment S-28: a bracket counts
  as citation-like only when it holds at least one digit, so a line with
  `[]` or `[ ]` in it is kept. A bracket holding a digit, of any script,
  still drops its line. Tests written first, in `tests/test_answer.py`
  (R-002, R-003).
- Decided: amendments S-25 to S-28 approved by the owner in chat on
  2026-12-05 (D-008). The owner chose the direction on 2026-12-05, relayed
  by the coordinating session; this session drafted the wording and put it
  to the owner.
- Changed: SPEC.md amended. R-047 added, old index versions are removed
  (S-27). R-011 gains a limit on the request body, 64 KiB, and a
  criterion for it (S-26). 47 requirements. Traceability: a row for
  R-047; the row for R-011 names the new limit.
- Changed: `contracts/c-006-question-answering.md` is version 0.4: rule
  C006-5 refuses a request body larger than 65,536 bytes before it is
  read as JSON (S-26). Still Proposed.
- Changed: `docs/design.md` amended. "Passages": a unit too long for a
  passage is cut again at line breaks, then sentence ends, then a space
  (S-25). The line grammar: a bracket is citation-like only when it holds
  at least one digit (S-28). The removal of old versions is marked with
  R-047, and R-047 has a row in "How each requirement is met" and in the
  tasks T-06 and T-10.
- Changed: `docs/spec-amendments.md` holds the wording of S-25 to S-28
  as approved. OQ-046, OQ-049 and OQ-055 are resolved; OQ-048 notes that
  its third point is decided. No code changes with this: each amendment
  is built as a task of its own, tests first.
- Fixed: a first call that wrote `QUERY out_of_scope` or `QUERY
  not_english` was read as a decline, because the reader returned the
  bare text for both forms. Only `DECLINE` declines now (R-006, R-030).
  Test written first, in `tests/test_pipeline.py`. Found by the
  coordinating session's review of pull request 104.
- Added: OQ-056 (an error that is not platform's library's passes through
  the pipeline; the HTTP layer turns it into "unavailable"), and a note on
  OQ-031 that the eval entry point drops `label` from the list of calls.
- Added: design task T-08, in part, `ask_boris/pipeline.py`: the steps
  of one question. It checks that the index holds this build's version
  before anything is asked; makes a first call that declines or rewrites
  the question, with the most recent earlier turns that fit; retrieves;
  makes a second call that answers from the numbered passages; and hands
  the output to the result builder. Every text call is made in one
  question of platform's library and none names a model. A limit becomes
  "limit reached"; no capacity or a fault is retried once for the whole
  request; no call is started with less than 25 of the 60 seconds left.
  It returns the result with the list of its calls. Retrieval is handed
  in as a function, because the retriever (T-07) waits on OQ-046. Tests
  written first: `tests/test_pipeline.py`, for R-001, R-005, R-006, R-008,
  R-009, R-010, R-013, R-014, R-020, R-021, R-028, R-029, R-030, R-040,
  R-042 and R-045, five of them through platform's library against
  platform's fakes.
- Added: OQ-053 (characters that JSON escapes count more than once in the
  size of a call, and nothing bounds that) and OQ-054 (what the pipeline
  asks of the retriever, set before the retriever exists).
- Changed: the test command installs its test tools from
  `requirements-test.lock`, a new lock with hashes read from the public
  package index (pytest, ruff, PyYAML and what pytest needs), and builds
  the two local folders, platform's library and this one, without looking
  anything up on the index. Before, the tools were installed at exact
  versions without hashes, and what they depend on at no stated version
  (OQ-051; part of OQ-050). Tests written first:
  `tests/test_test_tools.py`, for R-025.
- Fixed: a request body nested too deeply for Python's JSON reader made
  `request.parse` fail with an error of its own instead of refusing the
  request, and in the fake no result was returned. It is now refused as
  not JSON (R-011). Tests written first, in `tests/test_request.py` and
  `tests/test_fake_service.py`. Found by the coordinating session's
  review of pull request 100.
- Added: OQ-055 (no limit on a body's size in bytes, with a proposed
  wording; a question of invisible characters only is not "empty").
- Added: a first part of design task T-10, `ask_boris/request.py`: the
  checks on a request as functions that call nothing. `parse` refuses a
  body that is not in the form of C-006 (rule C006-5), an empty question,
  a question over 500 characters, more than 6 earlier turns or more than
  4,000 characters of them, naming the limit and repeating nothing that
  was sent (R-011). `check_where_from` refuses an origin that is not the
  site's, no origin, and a body not declared as JSON (R-038). Tests
  written first: `tests/test_request.py`.
- Changed: the fake of the service applies the same checks, so a page
  that passes its tests against the fake sends what the real service will
  accept: the body's declared type always, the origin when the fake is
  started with `--origin`. A question that begins with "fake:" and is not
  on the written list is refused instead of answered, so a typing mistake
  in a test cannot pass (R-046). From the coordinating session's review
  of pull request 93.
- Changed: the updater's module and two tests state its bound on the
  maximum: it is checked before each batch, so an update passes it by one
  batch at most, and a last batch that passes it still completes the
  version (R-019). No behaviour changed.
- Added: OQ-050 (every install must take platform's library from this
  repository, never from a package index; open for the Railway build),
  OQ-051 (a hash-checked lock for the test tools) and OQ-052 (the gate
  does not run these tests when the harness's lock or platform's library
  changes), from the coordinating session's review of pull request 95.
- Added: design task T-06, in part, `ask_boris/updater.py`: an update
  embeds only the texts with no embedding yet, batch by batch, writes the
  version computed from its passages and marks it complete. It stops and
  fails when it has used its maximum with texts left, keeping what it
  embedded; it passes a refusal or fault of platform's library on
  unchanged and calls nothing again; it counts its own estimate where no
  usage is reported; it refuses a synthetic passage unless it is a
  development update; one update runs at a time on a store. It reports
  every call in the form the eval harness asks of a preparation step.
  Tests written first: `tests/test_updater.py`, for R-017, R-018, R-019
  and R-029, the last three of them through platform's library against
  platform's fakes.
- Changed: platform's library is this package's first dependency. The test
  command installs it from `platform/lib/python`, with the packages it
  needs at the exact versions and hashes of
  `evals/harness/requirements.lock`, the pins an eval run is installed
  with. This project needs no `requirements.lock` of its own yet: it
  imports nothing beyond platform's library (C-005, rule C005-10).
- Added: OQ-049: no requirement asks for old index versions to be removed,
  so the updater removes none. A requirement is proposed for the owner.
- Fixed: SPEC.md, the tables under "Thresholds in force" and "Thresholds
  from stage B". Six of their rows (R-036, R-002, R-037, R-007, R-005 and
  R-001) had been overwritten with traceability text by this session's own
  edits in pull requests 86 and 89: a search for a traceability row by its
  requirement's ID found the thresholds row first. The approved numbers
  are restored exactly as they were, and the text is on the six
  traceability rows it was meant for. No threshold was ever changed on
  purpose, and nothing read the damaged table: no eval set exists yet.
  Found by the `evals` session.
- Added: `tests/test_spec_tables.py`: the thresholds tables hold the
  approved numbers in the form the eval harness reads, and every
  requirement has exactly one traceability row. It fails on the damage
  above.
- Added: design task T-16, `ask_boris/fake_service.py`, the fake of the
  service for the site's tests (R-046). A program of its own, started
  with `python -m ask_boris.fake_service`; a written list of nine question
  texts brings each of the seven results, the three limits included; the
  ready check answers ready or not ready, set by a request of the fake's
  own; while not ready every question is "unavailable". It uses only
  Python's standard library, calls no model and listens on the loopback
  address only. Tests written first: `tests/test_fake_service.py`.
- Fixed: `ask_boris/store.py`, after the review of pull request 89: a
  version with no passages cannot be completed, and a search's limit below
  1 is refused.
- Added: design task T-05, the in-memory half, `ask_boris/store.py`: the
  interface every index store offers, and the store kept in memory for
  tests and dry runs. An embedding is kept once per text and model and
  never changed; a version is a list of passages and is searched only once
  complete; a search reads only its own version, by exact vector distance
  or by the words of the query. Tests written first:
  `tests/test_store_memory.py`, for R-018, R-019, R-036 and R-041. The
  Postgres store waits on the database (C-011).
- Fixed: `ask_boris/answer.py`, after the review of pull request 86: a
  citation mark is written in ASCII digits only, and a bracket that holds
  a digit of another script still drops its line.
- Added: OQ-048, four ordinary outputs that the line grammar turns into
  "does not know", for task T-19; one of them, an empty bracket, is with
  the owner as a change to the design's wording.
- Added: design task T-09, `ask_boris/answer.py`, the result builder. It
  reads the answering call's output line by line by the grammar of the
  design: control lines first, statement lines kept only when every mark
  is for a passage that was sent and no other bracket reads like a mark, a
  sentence without a mark dropped alone, a lead-in dropped with its list,
  a broken statement dropped to its end. Marks are renumbered, citations
  are built from the passages, the fixed "not covered" sentence is added
  for a marked gap, and lines beyond 1,200 characters are left out whole.
  Tests written first: `tests/test_answer.py`, for R-001 to R-005, R-007,
  R-012 and R-037.
- Changed: two readings the design left to the code, both on the side of
  dropping: a line that holds marks and no words is dropped alone, and
  `UNKNOWN` on any line gives "does not know" even beside kept lines.
- Changed: `ask_boris/results.py`: a result built directly is checked
  against C006-8 as the helper functions are, after the review of pull
  request 77.
- Fixed: `ask_boris/chunker.py`, after the review of pull request 83: a
  code block closes only on a fence that stands alone, and a path is
  escaped in the link.
- Changed: OPEN_QUESTIONS.md, a note under OQ-031 on two additions to
  C-005 that `evals` reports approved.
- Added: design task T-04, in part, `ask_boris/chunker.py`: a source is
  cut at headings, a long section at paragraphs or list items, a long
  table by row with its header; each passage has its title, heading trail,
  section and a link to its file on GitHub at the pinned commit, with the
  anchor GitHub gives the heading; status marks for open questions,
  unapplied proposals, drafts, proposed contracts and the undecided
  section; a hash per passage and per embedded text; the index version
  over the passages that are not synthetic; the estimate of units and the
  rule for an update's maximum. Tests written first:
  `tests/test_chunker.py`, for R-004, R-008, R-018, R-019 and R-021.
- Changed: not built in T-04: the recorded index version file and the
  command that checks it. They need the pin file (T-03) and GitHub from
  the `tests` job (P-010 (l)).
- Added: OQ-046, a paragraph, item, row or code block too long for a
  passage, which the design does not cover: 58 of 2,061 passages on this
  repository's documents, the largest 9,662 characters. OQ-047, three
  figures in the approved documents that the chunker's measurement
  corrects: 2,061 passages, not 600 to 900; a maximum of 550 units, not
  500.
- Added: design task T-02, `ask_boris/results.py`: the seven results of
  C-006 with their HTTP status and fields, and the English wording of the
  six that are not answers. `unavailable` and `no capacity` take no
  argument, so no detail of a failure can reach a visitor. Tests written
  first: `tests/test_results.py`, for R-010, R-013, R-014, R-040 and
  rules C006-8 and C006-9.
- Changed: the test tools are pinned to exact versions (pytest 9.2.0, ruff
  0.17.6, PyYAML 6.0.4), so a new release cannot fail the gate on an
  unrelated change.
- Added: design task T-01. The installable package `ask_boris` (empty),
  `pyproject.toml`, the test command `scripts/test.sh` (pytest and ruff in
  a throwaway environment), and `platform.yaml` naming the service `api`,
  the Railway target, 256 MB and the test command. Tests written first:
  `tests/test_description.py` and `tests/test_package.py`, for R-025 and
  R-023.
- Changed: `platform.yaml` does not yet name the eval command or the key
  names. The gate's `evals` and `keys` jobs run on every push to `main`,
  and neither the harness's script nor a Railway service exists. R-025 is
  met in part; an expected-failure test marks the gap.
- Changed: STATUS.md: phase Build, with the state of every task and what
  each waits for. SPEC.md: traceability rows for R-023 and R-025.
- Fixed: `docs/design.md`, "How each requirement is met", had no row for
  R-046, which amendment S-24 added. The row is added (task T-16, form to
  be agreed with `site`, OQ-045). No decision changes.
- Decided: `docs/design.md` approved by the owner in chat on 2026-12-05
  (D-008), with decision records ADR-0001 to ADR-0004, now Accepted. Tests
  and eval cases may now be written, then code; none has been.
- Decided: amendments S-18 to S-24 to SPEC.md approved by the owner in
  chat on 2026-12-05 (D-008), from the review of the design.
- Changed: SPEC.md amended. R-046 added, a fake of the service for the
  site (S-24). R-024 allows the index update of a deploy and a bounded 45
  seconds after a response (S-18, S-19); R-042 starts no call with under
  25 seconds left; R-015 and R-040 say what "not ready" is (S-20); R-019
  holds the rule for an update's maximum, 500 units today and never above
  750 without a spec change, and the figures for the source material are
  corrected (S-21); R-001's third criterion is a fixed sentence, proven by
  a test (S-22); R-034 counts invalid requests in telemetry only (S-23).
- Changed: contract C-006 to version 0.3 (S-20).
- Changed: `docs/design.md`, final edits before the owner's decision. A
  control line is matched in capitals exactly as written, so "Unknown
  fields are refused [2]." is an ordinary line. A markless line is dropped
  alone when it ends a sentence, with the list items after it when it ends
  in a colon, and with every line up to the end of the statement
  otherwise. Each shown line is written as text, marks, full stop. The
  serving role may also stamp the day its index version was last used. A
  question uses at most two database connections. C-001, C-002, C-005 and
  C-009 are Active (D-069), so no task waits for a contract; the fake is
  built as this project's own side of C-006 and handed over once C-006 is
  Active. Task T-19 added: writing and tuning the rules of both calls
  against the line grammar.
- Changed: amendments in `docs/spec-amendments.md`: S-18 names S-19's
  allowance as an exception; S-19 keeps "no capacity" when the call that
  would be retried ended so, and notes that 45 seconds now applies to
  every request; S-21 says which estimate and gives today's figures; S-22
  says a partial answer looks complete when the model does not flag it;
  S-23 covers a failed write of the day's numbers. Not approved.
- Changed: OPEN_QUESTIONS.md: OQ-045 raised (the fake's form, for `site`);
  P-011 marked Applied (pull request 70, D-069).
- Changed: `docs/design.md` (commit 28e16f6): the eval entry points print
  nothing and raise database errors again with a fixed message, taken in
  ahead of the owner's decision on two drafted changes of C-005 by
  `evals`, to which this project agreed.
- Changed: `docs/design.md` revised a third time. (1) The line rule has a
  full grammar: control lines first, mark groups, what counts as a
  citation-like bracket, list prefixes, closing punctuation after marks, a
  statement broken over two lines, renumbering; `UNKNOWN` on any line
  means "does not know". The claim about uncited text is worded as what
  code can guarantee. (2) The index is checked at the start of every
  question, on the question's one connection; every database step has a
  limit of 5 seconds. (3) Old versions: what is kept, what is deleted, and
  that the way back past the kept versions is a commit that reverts. (4)
  The tests that check the recorded index version and the pins need
  GitHub from the `tests` job, named as its own test level and asked of
  `platform`. (5) The cap is a rule with a ceiling of 750 units; the
  corpus is about 1,041,000 characters.
- Changed: amendments S-19 to S-24 in their final wording: 25 seconds as a
  number in R-042; one bound of 45 seconds in R-024; the database failing
  after handling began (S-20); the update's maximum inside R-019, with the
  stale figures of the spec listed (S-21); how R-001's third criterion is
  proven and what the visitor loses (S-22); every invalid request, an
  unreachable database and a late call counted in telemetry only (S-23);
  both ready answers, how a result is chosen, and no such way in the
  deployed service (S-24). Not approved; SPEC.md and C-006 are unchanged.
- Changed: `docs/design.md` revised a second time after a second round of
  review. By point: (1) the index version is computed over the passages
  that are not synthetic and is recorded in the commit, in
  `sources/index-version`; a test, the eval preparation, the image build
  and the production update each check it, which ties the version that
  passed to the version deployed. (2) The cap on an index update follows
  the corpus, which is about 1,023,000 characters and not the spec's
  723,000: one and a half times the estimate, 500 units today, with a
  test; a preparation that reaches it fails. (3) Citations are verified
  line by line, one statement to a line with its marks at the end, so no
  rule for sentence ends is needed; a partly covered question gets a fixed
  sentence that names no part. (4) A question while the index lacks the
  build's version is "unavailable" with no model call. (5) Removal of old
  versions is defined, with what a rollback past five does; a skipped
  update step is named as an unsolved risk. (6) The response is ready by
  second 58, the day's counts are written before it within 2 seconds, and
  nothing but the one late call and its telemetry happens afterwards. (7)
  Refused requests are counted in telemetry only; a view gives empty days
  as zeros; the start time is written in the first ready check. (8) Each
  task names the contract that must be Active; the fake service waits for
  C-006; the rules for the model calls are `.txt` files and are not
  indexed.
- Changed: amendments S-18 to S-20 reworded and S-21 to S-24 added in
  `docs/spec-amendments.md`, in their final wording for the owner. Not
  approved; SPEC.md and C-006 are unchanged.
- Changed: OPEN_QUESTIONS.md: OQ-043 and P-010 extended; proposal P-011
  added.
- Changed: `docs/design.md` and the decision records revised after an
  independent review of the draft. By finding: (1) the index is no longer
  updated by the service at start; the update is a command run as a step
  of the deploy, with rows keyed by content, versions as lists, a lock,
  committed batches, a cap of 250 units and no retry after a refusal
  (ADR-0004 rewritten). (2) The index version is computed from the
  passages and the embedding model, not from the pin file; the model's
  name is stored with each embedding. (3) The pin file leaves out the
  synthetic sources and the profile from this repository's entry, the
  reader checks that and that a pin is on the default branch, and a unit
  test asserts it. (4) Citations are verified sentence by sentence. (5)
  R-004 and R-017 are marked partly met for the site's pages, with task
  T-18. (6) Call 1 has an output limit, a smaller input and a cap on the
  rewritten question; the totals if it is labelled medium are stated. (7)
  The pipeline has a deadline and starts no call with under 25 seconds
  left. (8) Two database roles; the migration never runs in the serving
  process. (9) Access log off and no trust in proxy headers; no database
  write for a request from elsewhere; who fills an empty day and where
  wake time is measured are stated as open. (10) The requirement and task
  tables are generated from one list and agree; the test strategy names
  R-025, R-034, R-039 and R-042 at the right level; more status marks;
  links for table rows and repeated headings.
- Added: amendments S-18 to S-20 proposed in `docs/spec-amendments.md`:
  R-024 is about the serving process; a model call still in progress when
  the 60 seconds end; the ready check when the index is not ready. Not
  approved; SPEC.md and C-006 are unchanged.
- Changed: OPEN_QUESTIONS.md: OQ-043 rewritten, OQ-044 raised, P-010
  extended with points (g) to (j).
- Added: `docs/design.md` as a draft: components, the flows of a question,
  an index update and an eval run, how each of R-001 to R-045 is met, the
  interfaces, the data, the test strategy, deployment, risks and seventeen
  tasks. Status: Draft, not approved.
- Added: decision records ADR-0001 to ADR-0004, all Proposed: two model
  calls per question; the index in Postgres searched by vector and by
  text; sources pinned to versions; the production index updated when the
  service starts.
- Changed: OPEN_QUESTIONS.md: OQ-038 to OQ-043 raised; notes on OQ-020,
  OQ-023, OQ-024 and OQ-025 from platform's records; proposal P-010 for
  `platform`.
- Changed: STATUS.md: phase Design.
- Changed: proposals P-006, P-007 and P-009 marked Applied. The
  coordinating session applied them in pull request 66: C-006 registered at
  `contracts/c-006-question-answering.md`, still Proposed; D-067, how the
  site and `ask-boris` connect; D-068, the shared daily share accepted for
  now and no production deploy before a verified judged check. P-008 is
  with `platform`.

## 2026-12-04

- Decided: amendment S-17 to SPEC.md approved by the owner in chat on
  2026-12-04 (D-008).
- Changed: SPEC.md, eval plan: the thresholds under the heading "Thresholds
  in force", in the form the harness reads, and those of R-001 and R-008
  under "Thresholds from stage B"; moving to stage B is a spec change; the
  preparation may use at most 250 units. No threshold changed its value.
- Added: amendment S-17 proposed in `docs/spec-amendments.md`: the
  thresholds as one table the harness reads and one for stage B, as the
  approved `evals` spec requires (its R-048). Not approved; SPEC.md is
  unchanged.
- Decided: amendments S-1 to S-16 to SPEC.md approved by the owner in chat
  on 2026-12-04 (D-008), after an independent review.
- Changed: SPEC.md amended. R-037 to R-045 added; four judge calls a run
  and about 775 units (S-1); a foreign origin refused before any model call
  (S-2); the shared daily share accepted for now (S-3); "declined" and
  "does not know" separated (S-4); R-001 and R-008 not proven before a
  judge exists, and no production deploy in that stage (S-5); three cases
  for embedded instructions (S-6); the address requirement reworded (S-7);
  browser-direct stated as depending on the site (S-8); and the minor
  points S-9 to S-15. 55 eval cases.
- Changed: contract C-006 to version 0.2 (S-16).
- Changed: OPEN_QUESTIONS.md: OQ-026 resolved by the owner's approval.
- Added: `docs/spec-amendments.md`: sixteen amendments to the approved
  spec and to C-006, proposed after an independent review. Not approved;
  SPEC.md is unchanged.
- Decided: the owner's answers in chat from the review: one shared daily
  share is accepted while `ask-boris` is the only demo (OQ-034); no
  production deploy before judged checks run (OQ-035); four judge calls a
  run (OQ-036).
- Changed: OPEN_QUESTIONS.md: OQ-026 reopened, OQ-037 raised, P-009 added.
- Decided: SPEC.md approved by the owner in chat on 2026-12-04 (D-008),
  with its starting values and the points marked "proposed here". The
  design may now be started; it has not been.
- Changed: the eval plan of the draft spec follows the answers of the
  `evals` session to this project's eleven needs (OQ-031): thresholds per
  requirement, preparation of the index outside the run's 1,000 units, no
  repeated cases, and R-036 added for retrieval.
- Added: SPEC.md as a full draft: requirements R-001 to R-036 with
  acceptance criteria, the eval plan (case groups E-1 to E-5, a threshold
  per requirement, two stages before and after a judge is verified, what
  one run costs against the 1,000 units of D-061), the allowance arithmetic
  and the traceability table.
- Added: contract C-006, version 0.1, at
  `contracts/c-006-question-answering.md`: two requests, seven results,
  written for the browser calling the service directly.
- Decided: the owner's answers in chat on who calls the service (OQ-018),
  what a citation opens (OQ-006), which documents are indexed and where the
  profile and the repository list live (OQ-017), the strictness of the gate
  (OQ-029), how an answer appears (OQ-022), which operating numbers are
  published (OQ-027) and labelling answers for the judge (OQ-030).
- Changed: OPEN_QUESTIONS.md: OQ-005 to OQ-007, OQ-018, OQ-021, OQ-022 and
  OQ-026 resolved; OQ-029 and OQ-030 raised and resolved; OQ-031 to OQ-033
  raised; notes added to OQ-008, OQ-017, OQ-019, OQ-023, OQ-024 and OQ-027.
- Added: proposals P-006 to P-008: the location of C-006, the owner's
  decisions that bind `site`, and what the spec needs from `platform`.
- Changed: STATUS.md: phase Spec.
- Changed: proposals P-001 to P-005 marked Applied. The coordinating session
  applied them in pull request 45: D-059 and D-060, the amendment to D-049,
  the note on C-006, the new contract C-011 for database access, and the
  architecture file. From the same pull request, for the spec: the eval
  contract is split into C-005 (the run) and C-010 (the published result),
  and one eval run may use at most 1,000 Workers AI units (D-061).
- Decided: material the owner has already published may be sent in
  development and eval runs; a visitor's question is never an eval case
  (OQ-028, given by the owner in chat). P-004 now asks for D-049 to be
  amended to match.
- Decided: BRIEF.md approved by the owner in chat on 2026-12-04 (D-008).
  The spec may now be started; it has not been.
- Changed: BRIEF.md rewritten as a full draft: purpose, who asks and what a
  good answer is, source material, goals G-1 to G-8, non-goals, constraints
  with their decisions, dependencies and order of delivery.
- Decided: the owner's answers in chat on the audience, the source material,
  the "Ask" page, questions out of scope and the language, follow-up
  questions, the list of other repositories, personal questions, and
  publishing every eval result as measured (OQ-003, OQ-010 to OQ-016).
- Changed: OPEN_QUESTIONS.md: OQ-003, OQ-004 and OQ-009 resolved; OQ-010 to
  OQ-016 raised and resolved; OQ-017 to OQ-028 raised; notes added to
  OQ-001 and OQ-005 to OQ-008.
- Added: proposals P-001 to P-005 for the coordinating session: what C-006
  must carry, a contract for database access, the owner's decisions that
  bind `site` and `evals`, the question of real material in development,
  and two corrections to the architecture file.
- Changed: STATUS.md: phase Brief.

## 2026-12-03

- Added: repository initialized with CLAUDE.md, BRIEF.md (draft), STATUS.md,
  CHANGELOG.md, OPEN_QUESTIONS.md and docs/adr/.
- Added: SPEC.md (not started), and the spec gate between brief and design
  (D-019).
- Decided: cross-project decisions D-004 to D-019 recorded in
  ../shared/DECISIONS.md; the ones that bind this project are listed in
  CLAUDE.md and BRIEF.md, and the open questions they answer are resolved.

# Status: ask-boris

- Last updated: 2026-12-22
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-04; amended the same day, S-1 to S-17, on 2026-12-05, S-18 to S-24 and S-26, S-27, on 2026-12-06, S-29 to S-34, and on 2026-12-07, S-39, S-44, S-45 and the later ones in docs/spec-amendments.md, to S-63, S-65 and S-66 (C-015 agreed in S-59; retrieval and answering after the sixth to eighth runs in S-61 to S-63; C-016 agreed in S-65; go-live on the fixed checks in S-66) |
| Design document | Approved 2026-12-05; amended the same day, S-25 and S-28, on 2026-12-06 with S-29 to S-37, and on 2026-12-07 with S-38 to S-43, to meet C-011 version 0.2, and S-44 and S-46, and on 2026-12-08 with S-65 to S-68 (S-68: the release command, platform's release job) |
| Code | In progress: T-01 to T-13, T-14 (the start program, the image's passages, the Dockerfile and `build_paths`), T-16 and T-17's start-up change merged; T-21, the release command, built (S-68) and not run in production; the rest waits on the owner's material, on C-011 and on going live |
| Eval set and published result | 55 cases; 52 runs from 2026-12-07 to 2026-12-18 on the branch `eval-results`. No further runs (S-75) |
| Live deployment | None. Live from 2026-12-09 to 2026-12-22, then retired (D-078, S-75) |

## Now

**Retired on 2026-12-22** (D-078). The portfolio no longer calls the service
and its Railway service was deleted. The code, the eval set, the published
results and the database stay. What follows is the record of the build.

The build started on 2026-12-05 at the owner's word, relayed by the
coordinating session. Tests are written before the code they prove and
name their requirement. Everything runs on fakes: no key, no real model
call, no real database, nothing deployed.

| Task | State | Why it waits |
| --- | --- | --- |
| T-01 Skeleton, test command, `platform.yaml` | Merged (pull request 74) | The description does not yet name the eval command or the key names: see below. The owner chose to merge it so |
| T-02 The seven results and their wording | Merged (pull request 77) | |
| T-04 Chunker, index version | Merged in part (pull requests 83, 177) | Done: passages, links, status marks, hashes, the index version, the estimate and the maximum's rule; a unit too long for a passage is cut (S-25), so no passage is longer than 1,400 characters. Open: OQ-057. `ask_boris/version_file.py`: the keyless command that writes and checks the recorded version and prints the estimate and the maximum. The recorded file, `sources/index-version`, is in review with the pin file. Not done: its check in the `tests` job, which needs GitHub from that job (P-010 (l)). Readings: OQ-065 |
| T-09 Result builder | Merged (pull request 86) | Four ordinary outputs it turns into "does not know" are recorded for T-19 (OQ-048) |
| T-10 HTTP layer, the request checks only | Merged (pull request 100) | `ask_boris/request.py`: the checks of R-011 and R-038 as functions that call nothing; the fake service applies them. The rest of T-10 comes after T-08 |
| T-05 Index store, in-memory half | Merged (pull request 89) | |
| T-16 Fake service for the site | Merged (pull requests 93, 139, 165, 168) | Built with Python's standard library only. Started with `--ready-delay` or `--question-delay` it answers no sooner (S-34) |
| T-06 Index updater | Merged (pull requests 95, 121) | On the in-memory store and platform's fakes. Old versions are removed after a completed update (R-047, S-27); a question's retrieval records the day (S-31). Open: OQ-059 |
| T-07 Retriever | Merged (pull requests 120, 139) | `ask_boris/retriever.py`, on the in-memory store and a scripted embedding call, and through platform's fakes; built to the seam in OQ-054. The cut-off starts at 0.5, given by the owner on 2026-12-06, until the first eval runs measure it (OQ-033, OQ-058 (c)). Open: OQ-058 (a) and (b). The `retrieve` entry point for the harness is T-13 |
| T-08 Pipeline | Merged (pull requests 104, 112, 139) | `ask_boris/pipeline.py`, with the retriever handed in; it reaches the database only through retrieval (S-30). The wording of the two sets of rules is a first version (T-19). Open: OQ-053 |
| T-10 HTTP layer, the rest | Merged (pull requests 126, 139) | `ask_boris/service.py`, on Starlette, with `requirements.lock` for it and Uvicorn: both requests of C-006, the checks in order, the 64 KiB limit (S-26), the address, the response at second 55 (S-39; 58 until 2026-12-07), a ready check that uses no database (S-29). Not in it, waiting on the database: the day's numbers and telemetry (T-11), the start-up checks (T-12), the program that reads the settings and starts the server (T-14). Open: OQ-060 |
| T-03 Pin file and sources | Merged: the reader (pull request 173), the profile (212, 219), the pin file (214) and later pin moves (248) | `ask_boris/sources.py`: the pin file's form and the source reader with its three checks. `sources/sources.yaml`: this repository at a commit that holds the profile and the planted synthetic file (the one move outside OQ-038's rule the owner allowed on 2026-12-07), the profile, the planted file for development only, and the owner's twelve repositories with the files the owner chose (OQ-017; four C and C++ ones, README only, P-019; toy_store's README and two docs, site P-022; scout's README, site P-023), without change logs, open-question files and amendment logs (S-44, S-61). Those four moved on 2026-12-08 to their READMEs' shared header (P-019). 2,692 passages, an estimate of 421.5 units, a maximum of 650 (2026-12-18). The site's pages wait on T-18. Readings: OQ-064 |
| T-05 Postgres half | Merged | `PostgresStore` in `ask_boris/store.py` and its migration in `ask_boris/migration.py`, on psycopg 3: the same tests as the in-memory store, run against the throwaway Postgres of C-011, rule C011-21, which the test command now starts (S-43); the serving role's rights (S-42); at most five connections at once (S-38); a connection only inside `opened()`, which a retrieval and an update each use once. Readings: OQ-068. Not in it: where the migration and the store are called for a real eval run and the deploy (T-13, T-14) |
| The day's numbers of T-11 | Merged (pull request 259) | `ask_boris/day_numbers.py`, the `daily_numbers` table and its view `daily_numbers_by_day` in the migration, `add_question` and `day_rows` on both stores, and the write in the HTTP layer: within 5 seconds, never holding the response back (S-32, S-38, S-39, S-41). Readings: OQ-083. Open: OQ-041, OQ-027 |
| T-11, telemetry half | Merged (pull request 160) | Every request traced through platform's helper (R-033). Open: OQ-063 |
| T-12 Start-up checks | Merged (pull request 259); changed for S-66 (pull request 277, merged) | `ask_boris/startup.py`: in production, refuses to start when a passage in the image is synthetic (R-017); refuses an environment that is neither. Since S-66 it no longer reads the eval set (R-039). It reads only what it is given; the start program that reads the image and calls it is T-14 |
| T-13 Eval set, entry points | Merged: the entry points (pull request 184) and the eval set; real runs on `main` since 2026-12-07 | `ask_boris/evals.py`: `prepare`, `retrieve` and `answer`, on the in-memory store over a made-up fixture only in a dry run (S-37). `evals/eval-set.yaml`: 55 cases, stage A, approved by the owner on 2026-12-07; it passes the harness's dry run, and the version command keeps its expected sources at the pins and its stated maximum at the rule (OQ-069). `sources/example-questions.yaml` (C006-14). The real-run half, on the development database (S-37), in review with T-14's first part. Readings: OQ-067 |
| T-14 Image, first eval run | First part merged (pull request 230); the start program and the image's passages merged (pull request 259): the eval command runs on `main`; the first real run failed on quality (29 of 55; OQ-071 to OQ-076) | Later part, which waits: the Railway image, the program that starts the service, its keys in `platform.yaml`, and the production index update (OQ-039, resolved; T-21). Merged: `ask_boris.serve`, which reads its settings, runs the start-up checks and starts the server with no access log and no trust in proxy headers, and `ask_boris.image`, which writes the pinned passages the image holds (`build/passages.json`). Merged: the Dockerfile (pull request 280; S-67), built and started locally in production mode, where its ready check answers. Merged: `build_paths` in `platform.yaml` (pull request 284), so platform's Railway plan builds the image from the repository's root (C-001; OQ-039, resolved). Still waiting: the key names and the `release:` line in `platform.yaml`, together with the go-live change (after the Railway service, which is created at the owner's word, R-039), and the first run of the release command, T-21 (S-68), at go-live |
| T-15, T-19 Measuring and tuning | T-15 begun in production on 2026-12-09: the wake (3.79 s, twice), one question to a sleeping service (16.75 s), and the first release's units (461 against an estimate of 411). Readings in OQ-023, OQ-044 and OQ-033. Not yet: memory, connection time, a week's answer times from telemetry, setting the starting values again | |
| T-17 Go-live on the fixed checks | Merged (pull request 277): the start-up check no longer refuses stage A, and a test holds the disclosure (pull request 277). Waits on T-21 and platform's release job (S-68; OQ-043 resolved) and the owner's word | S-66, approved 2026-12-08 (OQ-085) |
| T-20 Stage B, judged checks | Waits on a verified judge and the owner's labels (evals OQ-072) | S-64's second part, parked. After S-66 it no longer holds back going live |
| T-21 The release command | Built (`ask_boris/release.py`, `scripts/release.sh`, tests in `tests/test_release.py`). The `release:` line and the key names are in `platform.yaml` in review (the go-live pull request), now that the service `api`, production's database and keys exist (platform's record, pull request 303); not run in production. The merge runs the first release | `python -m ask_boris.release`, run by platform's release job (its R-083, ADR-0010) before a version serves. The first release runs on that merge, not by hand with `release.yml` (S-69, approved 2026-12-09) |
| T-22 The question log | Merged, switched off (pull request 341, d43482b, 2026-12-09): `ask_boris/question_log.py`, the migration's table, rights and purge (12 days, S-73), the write in `ask_boris/service.py`, the switch in `ask_boris/serve.py`, the purge in `ask_boris/release.py`; 59 test cases. GitHub started no workflow run for d43482b's push to `main`, so its release did not run; the next merge that touches this folder runs the migration in production | Switched on only once the release has created the table in production, platform's daily purge runs (its R-084, C-011 rule C011-23), and at the owner's word. The site's pages say what is kept (C006-15, `/privacy`), live since 2026-12-09 |
| T-18 Reader for the site's pages | Waits on `site` | How pages map to addresses (OQ-017 (c)) |

Found while doing T-01, not in the design: the gate's `evals` and `keys`
jobs are switched on for every push to `main`. Naming the eval command in
`platform.yaml` before `evals/bin/run-evals.sh` and this project's eval
set exist would fail the gate on `main`; listing key names before a
Railway service exists is likewise premature. So T-01's description names
only the test command and the memory budget. SPEC.md R-025 is therefore
met in part; a test marked as an expected failure holds the place and
fails loudly once the eval command is added. The eval command comes with
T-13 and T-14, the key names with T-14.

Also to know: `platformctl railway plan` now lists a service for
`ask-boris`. Since S-66 (SPEC.md R-039, OQ-085) it no longer waits on
stage B: it is created at the owner's word.

SPEC.md is approved, with amendments S-1 to S-72: 48 requirements (R-048, the question log, added by S-70 and amended by S-71 and S-72 on 2026-12-09). The
design was approved on 2026-12-05 and amended the same day (S-25, S-28).
Contract C-006 is Active since 2026-12-06, when the site's spec was
approved and agreed to version 0.5 (D-069). It is at version 1.0 since
2026-12-09, the first production deploy: approved by the owner and agreed
by the site (its S-14), with the measured wake time in C006-4. Version 1.1, the same day, adds what the question log keeps
(C006-12) and what the page says first (C006-15), with S-70.

## Next

- C-011 is Active since 2026-12-07. The Postgres half of T-05 is built; next, the day's numbers of T-11, and a real eval run's preparation on the development database (T-13). `platform` gives the gate's `evals` job a concurrency group per project (C011-14) and marks the contract file 1.0.
- The owner accepted every recorded reading on 2026-12-07 (OQ-047 to OQ-068, except OQ-050, OQ-052 and OQ-060 (c), which are with `platform` and `evals`). S-46 (a passage weighed as the library weighs it; no answering call above 3,000 estimated tokens) is to be built in the retriever and the pipeline.
- Real eval runs on 2026-12-07: 29, 29, 26, 42, 46, then 49 of 55 (gate run 47786005273). Every requirement met except R-009 (1 of 2): e2-07 ends "does not know". In review: `ask_boris.case_look` (S-58), for the owner to run on e2-07 with the development keys (OQ-076). Asked of platform: a temperature of 0 (its pull request 242). Open: OQ-076.
- What else is left needs T-03 and T-13 (T-12, T-14).
- `platform` answers proposals P-008 and P-010 (its OQ-064).

## Blocked on

For the build:

- The database: C-011 is Active since 2026-12-07; the development
  database exists since 2026-12-06. The store's tests use only the
  throwaway Postgres of C011-21 (owner, 2026-12-07); nothing of this
  project has used the development database yet.
- The visitor's address is read on Railway since 2026-12-04; not seen for
  IPv6 (OQ-020).
- C-006 is Active since 2026-12-06 (D-069), at version 1.0 since
  2026-12-09 and 1.1 the same day (the question log, S-70; the log stays
  off until the site's page says what is kept). The site's origin is `https://bok1c4.com`; the service is
  reached at its Railway address, and whether the owner's domain goes in
  front is open (OQ-032).
  C-001, C-002, C-005 and C-009 are Active since 2026-12-05 (D-069); C-009
  is at version 0.6 since 2026-12-07, which lets development send material
  the owner has published (C009-29; this project agreed). The
  harness behind C-005 has a dry run; a real run is not built yet.
- Going live no longer waits on a judge (S-66, OQ-085, reversing OQ-035).
  It goes live on the fixed checks, and `evals/DISCLOSURES.md` says that no
  judge measures R-001 or R-008. Stage B follows once a judge is verified
  (T-20).
- Nothing is measured; every starting value is to be set again after the
  first runs (OQ-033).

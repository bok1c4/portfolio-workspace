# Status: ask-boris

- Last updated: 2026-12-07
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-04; amended the same day, S-1 to S-17, on 2026-12-05, S-18 to S-24 and S-26, S-27, on 2026-12-06, S-29 to S-34, and on 2026-12-07, S-39 and S-44 and S-45 |
| Design document | Approved 2026-12-05; amended the same day, S-25 and S-28, on 2026-12-06 with S-29 to S-37, and on 2026-12-07 with S-38 to S-43, to meet C-011 version 0.2, and S-44 and S-46 |
| Code | In progress: T-01, T-02, T-04 (in part), T-05 (in-memory half; the Postgres half in review), T-06, T-07, T-08, T-09, T-10, T-11 (telemetry half) and T-16 merged, with S-29 to S-31 and S-34; the rest waits on the owner's material, on C-011 and on the eval set |
| Eval set and published result | None |
| Live deployment | None |

## Now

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
| T-03 Pin file and sources | The reader merged (pull request 173), the profile merged (pull request 212); the pin file in review | `ask_boris/sources.py`: the pin file's form and the source reader with its three checks. `sources/sources.yaml`: this repository at the commit that added the profile, the profile, and the owner's six repositories at their default branches' commits of 2026-12-07, with the files the owner chose (OQ-017), without change logs and open-question files (S-44). 2,461 passages, an estimate of 382 units, a maximum of 600. The site's pages wait on T-18. Readings: OQ-064 |
| T-05 Postgres half | In review (branch `feat/ask-boris-postgres-store`, on top of the S-38 to S-43 pull request) | `PostgresStore` in `ask_boris/store.py` and its migration in `ask_boris/migration.py`, on psycopg 3: the same tests as the in-memory store, run against the throwaway Postgres of C-011, rule C011-21, which the test command now starts (S-43); the serving role's rights (S-42); at most five connections at once (S-38); a connection only inside `opened()`, which a retrieval and an update each use once. Readings: OQ-068. Not in it: where the migration and the store are called for a real eval run and the deploy (T-13, T-14) |
| The day's numbers of T-11 | Waits on T-05 | Its table, view and write, with S-32, S-38, S-39 and S-41 |
| T-11, telemetry half | Merged (pull request 160) | Every request traced through platform's helper (R-033). Open: OQ-063 |
| T-12 Start-up checks | Waits on T-03 and T-13 | It reads the passages and the eval set in the image |
| T-13 Eval set, entry points | The entry points merged (pull request 184); the eval set waits on the owner's material | `ask_boris/evals.py`: `prepare`, `retrieve` and `answer`, on the in-memory store over a made-up fixture only in a dry run (S-37), checked against the harness's rules. The harness sets `EVALS_DRY_RUN` once `evals` builds its side (evals OQ-071). Readings: OQ-067. The profile case and the pay case need the profile (OQ-017). How a case names a source is designed (S-35), and the version command keeps expected sources at the pins (in review; OQ-069, accepted) |
| T-14 Image, first eval run | Waits on `platform` and `evals` | The database, the eval job, how a build gets platform's library (OQ-039) |
| T-15, T-19 Measuring and tuning | Wait on T-14 | |
| T-17 Stage B, go-live | Waits on a verified judge, the owner's labels and the deploy step (OQ-043) | |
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
`ask-boris`. It is not to be created before the eval set has reached stage
B (SPEC.md R-039).

SPEC.md is approved, with amendments S-1 to S-34: 47 requirements. The
design was approved on 2026-12-05 and amended the same day (S-25, S-28).
Contract C-006 is Active since 2026-12-06, when the site's spec was
approved and agreed to version 0.5 (D-069). Version 0.6, approved by the
owner on 2026-12-06 with S-33 and S-34, answers the site's seven points
(OQ-062) and waits on the site's agreement.

## Next

- C-011 is Active since 2026-12-07. The Postgres half of T-05 is built; next, the day's numbers of T-11, and a real eval run's preparation on the development database (T-13). `platform` gives the gate's `evals` job a concurrency group per project (C011-14) and marks the contract file 1.0.
- The owner accepted every recorded reading on 2026-12-07 (OQ-047 to OQ-068, except OQ-050, OQ-052 and OQ-060 (c), which are with `platform` and `evals`). S-46 (a passage weighed as the library weighs it; no answering call above 3,000 estimated tokens) is to be built in the retriever and the pipeline.
- The eval set (T-13). The owner approved its 15 cases with a text call, the example questions and the profile additions on 2026-12-07. Order: the profile and the planted synthetic file reach `main` (this change); the pin moves once to a commit that holds them, with a `synthetic` entry (owner, 2026-12-07: one move outside OQ-038's rule); the eval set's 55 cases, the example questions file and S-35's rewrite of expected sources go with that move, checked by a dry run. The eval command is named in `platform.yaml` in a later change, after the owner has seen a dry run and the real-run half of the entry points is built. Then the start-up checks (T-12).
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
- C-006 is Active since 2026-12-06 (D-069); version 0.6 waits on the
  site's agreement. The site's origin is `https://bok1c4.com`; the
  service's public address is open (OQ-032).
  C-001, C-002, C-005 and C-009 are Active since 2026-12-05 (D-069). The
  harness behind C-005 has a dry run; a real run is not built yet.
- C-009's rule C009-29 still says "synthetic only"; D-049 is amended to
  allow published material in development and eval runs (OQ-028), and the
  rule is `platform`'s to change.
- The source material the owner supplies: the profile and the list of other
  repositories (OQ-017).
- Going live waits on a verified judge: the owner's labelled answers, and a
  judge model allowed by `platform` and verified by `evals` (OQ-035).
- Nothing is measured; every starting value is to be set again after the
  first runs (OQ-033).

# Status: ask-boris

- Last updated: 2026-12-06
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-04; amended the same day, S-1 to S-17, on 2026-12-05, S-18 to S-24 and S-26, S-27, and on 2026-12-06, S-29 to S-32 |
| Design document | Approved 2026-12-05; amended the same day, S-25 and S-28, and on 2026-12-06 with S-29 to S-32 |
| Code | In progress: T-01, T-02, T-04 (in part), T-05 (in-memory half), T-06, T-07, T-08, T-09, T-10 and T-16 merged, with S-29 to S-31; the rest waits on the owner's material, on C-011 and on the eval set |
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
| T-04 Chunker, index version | Merged in part (pull request 83) | Done: passages, links, status marks, hashes, the index version, the estimate and the maximum's rule; a unit too long for a passage is cut (S-25), so no passage is longer than 1,400 characters. Open: OQ-057. Not done: the recorded version file and the command that checks it, which need the pin file (T-03, the owner) and GitHub from the `tests` job (P-010 (l)) |
| T-09 Result builder | Merged (pull request 86) | Four ordinary outputs it turns into "does not know" are recorded for T-19 (OQ-048) |
| T-10 HTTP layer, the request checks only | Merged (pull request 100) | `ask_boris/request.py`: the checks of R-011 and R-038 as functions that call nothing; the fake service applies them. The rest of T-10 comes after T-08 |
| T-05 Index store, in-memory half | Merged (pull request 89) | |
| T-16 Fake service for the site | Merged (pull requests 93, 139) | Built with Python's standard library only. The site accepts its form and asks for a way to delay a response (OQ-062), a spec change for the owner |
| T-06 Index updater | Merged (pull requests 95, 121) | On the in-memory store and platform's fakes. Old versions are removed after a completed update (R-047, S-27); a question's retrieval records the day (S-31). Open: OQ-059 |
| T-07 Retriever | Merged (pull requests 120, 139) | `ask_boris/retriever.py`, on the in-memory store and a scripted embedding call, and through platform's fakes; built to the seam in OQ-054. The cut-off has no value yet (OQ-033). Open: OQ-058. The `retrieve` entry point for the harness is T-13 |
| T-08 Pipeline | Merged (pull requests 104, 112, 139) | `ask_boris/pipeline.py`, with the retriever handed in; it reaches the database only through retrieval (S-30). The wording of the two sets of rules is a first version (T-19). Open: OQ-053 |
| T-10 HTTP layer, the rest | Merged (pull requests 126, 139) | `ask_boris/service.py`, on Starlette, with `requirements.lock` for it and Uvicorn: both requests of C-006, the checks in order, the 64 KiB limit (S-26), the address, the response at second 58, a ready check that uses no database (S-29). Not in it, waiting on the database: the day's numbers and telemetry (T-11), the start-up checks (T-12), the program that reads the settings and starts the server (T-14). Open: OQ-060 |
| T-03 Pin file and sources | Waits on the owner | The profile and the repository list (OQ-017); who moves the pin (OQ-038) |
| T-05 Postgres half, the day's numbers of T-11 | Waits on C-011 | A development database exists since 2026-12-06, but C-011 is a draft, not an interface to build against (root rule 2); no real database until the owner says so |
| T-11, telemetry half | Can start | C-002 is Active |
| T-12 Start-up checks | Waits on T-03 and T-13 | It reads the passages and the eval set in the image |
| T-13 Eval set, entry points | Waits on the owner's material and a design point | The harness's dry run exists. The profile case and the pay case need the profile (OQ-017); how a source is named in a case, so that cases survive a move of the pin, is not designed |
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

SPEC.md is approved, with amendments S-1 to S-32: 47 requirements. The
design was approved on 2026-12-05 and amended the same day (S-25, S-28).
Contract C-006 is at version 0.5 and Active since 2026-12-06, when the
site's spec was approved and agreed to it (D-069). The site's seven
points on it are OQ-062.

## Next

- Build what the owner approved on 2026-12-05, each as a task of its own,
  tests first. Done: S-25 (the chunker), S-28 (the result builder) and
  S-27 (the updater removes old versions on the in-memory store, R-047).
  To do: the limit on a request body, with the HTTP layer (S-26).
- What is left needs the database or the harness: T-11, T-12, the
  Postgres half of T-05, T-13, T-14.
- The owner sees OQ-053 (escaped characters count in the size of a call),
  OQ-047 (three stale figures), OQ-057 (two cuts the design does not
  name), OQ-058 (how the retriever merges and counts), OQ-059 (three
  readings of R-047) and OQ-060 (three points of the HTTP layer).
- The owner answers OQ-038 and supplies the profile and the repository
  list (OQ-017).
- S-29, S-30 and S-31 are built: the ready check uses no store and the
  fake has one answer; the index is asked for and the day recorded at
  retrieval, after the first call. S-32 comes with the day's numbers
  (T-11).
- `platform` answers proposals P-008 and P-010 (its OQ-064).

## Blocked on

For the build:

- The database: a development database exists since 2026-12-06, but its
  contract, C-011, is still a draft (OQ-019).
- The visitor's address is read on Railway since 2026-12-04; not seen for
  IPv6 (OQ-020).
- C-006 is Active since 2026-12-06 at version 0.5 (D-069); the site's
  seven points are OQ-062. The service's public address is open (OQ-032).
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

# Brief: evals

- Status: Approved 2026-12-04
- Last updated: 2026-12-04
- Amended: 2026-12-04, the wording on eval data brought in line with D-049
  as amended, with the owner's approval in chat
- Amendment drafted 2026-12-04, awaiting the owner's approval: G-6 and the
  allowance constraint name preparation and the judge's measurement as
  apart from a run's 1,000 units (OQ-036, OQ-037)

Rewritten by the `evals` project session on 2026-12-04 from the decisions in
../shared/DECISIONS.md and from what `platform` has already built for an eval
run, and approved by the owner in chat on 2026-12-04. The approval covers
the points marked as proposed here, which no earlier decision covered. Points marked "owner" were given by
the owner in chat on 2026-12-04. Unknowns are in OPEN_QUESTIONS.md.

## Purpose

Every AI feature in this workspace must ship with an eval set and a published
result (root rule 5), and a failed eval run must block a deploy (D-033). If
each project solved that alone there would be four runners, four ways of
scoring and four kinds of result page, and no reader could compare them or
trust them.

`evals` is the one harness all of them use. A project brings its eval set;
the harness runs it, scores it, says pass or fail to the deploy gate, and
produces the result the site publishes. It is its own project (D-010) so that
the rules of scoring are written once, in the open, and are the same for
every project.

The portfolio's claim is that these AI features are measured, not just
demonstrated. This project is what makes that claim checkable.

## Who uses it

- **Project sessions** (`ask-boris` first, then `odoo-copilot`, `doc-intake`,
  `incident-agent`). They write eval cases for their own feature and need one
  documented way to have them run and scored.
- **CI.** The `evals` job of platform's `gate` workflow runs a project's eval
  command on the merged commit and reads only whether it passed.
- **Readers of the site**: an engineer or hiring manager who wants to know
  how good a feature is, how that was measured, and whether the number can
  be believed.
- **The owner**, who reads a failed run to see what got worse, and uses
  results to decide which model serves which label (D-043).

## What a project hands over, and what it gets back

A project hands over:

- its eval set, kept in its own folder (D-038): cases with an input, what a
  good output looks like, and the requirement each case proves (root rule 4);
- a way for the harness to call the feature under test;
- the pass thresholds from the eval plan of its approved spec;
- one line in its project description naming the command that runs all of
  this through the harness (C-001).

It gets back:

- a verdict as the command's exit status: pass, or fail;
- a result: every case's score, the totals per requirement, the thresholds
  they were held to, which models answered and which judged, what the run
  cost of the daily allowance, and anything that was not measured;
- a published page on the site built from that result.

The exact shape of each is the contract C-005, which is Proposed and not yet
defined (OQ-011, OQ-012).

## Goals

- **G-1 One way to run an eval set.** Any project with an AI feature can have
  its eval set run and scored by naming one command, without writing a
  runner of its own (D-010, D-038, C-001, C-005).
- **G-2 A verdict that gates the deploy.** A run passes only when it finished
  and every threshold was met. A run that failed a threshold, was refused a
  model call for lack of allowance or capacity, or stopped for any other
  reason fails. The exit status is the whole verdict, because that is all
  platform's gate reads (D-033, SQ-018, platform SPEC.md R-005).
- **G-3 One result format.** Every finished run produces a result in one
  format for all projects, complete enough that a reader can see what was
  measured, on which version, by which models, and what was left out (C-005).
- **G-4 Published results.** A result from a run on `main` becomes a public
  page on the site, for every project, with earlier results kept so a reader
  can see the trend. Failed runs are shown as plainly as passed ones, and a
  run that did not finish is listed with its reason and no score (D-017,
  D-029, D-037; owner, OQ-012).
- **G-5 Scoring that can be believed.** A case is scored by a
  fixed check wherever one can decide it, and by a judge model only where
  none can. The judge comes from a different model family than the model
  judged (SQ-009). The judge is itself measured against cases the owner has
  labelled by hand, and its agreement with them is published next to the
  results it stands behind (owner, OQ-018). Fixed checks first is proposed
  here. A result never hides which cases a model judged.
- **G-6 Fits the free allowance.** A run costs no money and uses at most a
  quarter of the development share of the daily model allowance, 1,000
  Workers AI units, so that eval runs do not crowd out each other or the
  owner's own development (D-044, D-048; owner, OQ-013). Two things are
  measured apart from that: a project's preparation before its cases, and
  the rare measurement of a judge, which may use up to 2,000 units (owner,
  OQ-036, OQ-037). Running out is a failed run, never a pass and never a
  silently smaller run.
- **G-7 Traceable to requirements.** Each case names the requirement it
  proves, and a result shows, for each requirement, which cases stand behind
  it and how they scored (D-019, root rule 4).
- **G-8 Proven on `ask-boris` first.** The harness is built against the needs
  of its first user, `ask-boris`, and is done for the presentable portfolio
  when `ask-boris` deploys behind it and its eval page is on the site
  (D-022, D-023).
- **G-9 Followable.** Documented well enough that another engineer can
  follow the decisions and add an eval set to a new project without asking.

## Non-goals

- Writing, owning or changing any project's eval cases, expected outputs or
  thresholds. They belong to the project being evaluated (D-038).
- The AI features under test, and fixing what an eval finds.
- The deploy mechanism. The workflow, its jobs and its keys belong to
  `platform` (D-055); the site's gate belongs to `site` (SQ-017). `evals`
  supplies the verdict, not the wiring.
- Choosing which model serves which label. `evals` produces the evidence;
  the model map is platform's configuration and the owner's decision
  (D-043).
- Any path to a model other than platform's client library, and any model
  that costs money (D-042, D-052, D-053).
- A deployed service or a dashboard of its own. The harness runs inside CI
  and its public face is the pages the site shows, so nothing of `evals`
  runs on Railway or Vercel (owner, OQ-010).
- Scheduled eval runs. For now an eval set runs when its project, the
  harness or the model map changes, not on a timer (owner, OQ-019).
- Scoring real visitors' conversations. Production stores no prompt or
  answer text, and a visitor's question is never used as an eval case
  (D-049).
- People scoring cases as part of a gate. A gate must be able to run with
  nobody present.
- Load tests, uptime and cost figures. `platform` publishes those (D-018,
  D-032).
- Public benchmarks, leaderboards or a general-purpose eval framework. It
  serves the projects in this workspace.

## Constraints

- **Where it runs.** In GitHub Actions (D-002, D-033), inside the `evals` job
  of platform's `gate` workflow (D-055): once per change, on the merged
  commit on `main`, never on a pull request, with development keys, and
  within that job's time limit, 30 minutes today. A change can therefore be
  merged and then fail its evals; the deploy is skipped and the previous
  version keeps serving (platform docs/design.md, "Eval gate").
- **The verdict is an exit status.** The gate reads nothing else, and
  `platform` is not a consumer of C-005 (platform OQ-023, answered by the
  owner).
- **Models.** Free models only, reached solely through platform's Python
  library `portfolio_platform.models` (C-009; D-003, D-042, D-043, D-053).
  No call may cost money and no provider may train on prompts (D-052). The
  harness never calls the gateway or a provider itself.
- **Language.** Python, because the client library exists only in Python
  (D-053).
- **Allowance.** Eval runs count as development and draw on its 40 percent
  share (D-048): 4,000 Workers AI units and 20 OpenRouter requests a day
  (platform SPEC.md R-048), shared by every project's eval runs and all other
  development. By the estimate in SQ-009, not measured, one question to the
  hard model costs about 123 units, so the whole share is roughly 30 such
  calls. One run may use at most 1,000 units (owner, OQ-013), about 8 such
  calls or about 26 to the medium model. Eval sets must be small and judge
  calls few.
- **When a run happens.** When a change touches the project, the harness or
  platform's model map (owner, OQ-019). Platform's workflow covers only the
  first today (P-004).
- **Naming a model.** Only a development call may name a model, and only one
  on the allowed list in platform's configuration (D-050). That list is
  empty today, so no judge can be named yet (OQ-016).
- **Repeatability is not given.** C-009 offers no seed and no temperature
  setting, and free models change without notice. A result must not claim
  more precision than that allows (OQ-017).
- **Data.** Eval cases are synthetic or drawn from material the owner has
  already published (D-049, ask-boris OQ-028); no client or employer code,
  data or schemas (root rule 6). Development and eval runs may store prompt and
  answer text, production never does (D-049). Ground truth that a feature
  under test must not see, as for `incident-agent`, stays hidden from it
  (D-013).
- **Telemetry.** Eval runs send telemetry as development, through platform's
  pipeline (C-002).
- **Publishing.** The site's code is in another repository, deployed by
  Vercel (D-037), and it publishes every project's eval page (D-017). The
  gate job's token can only read this repository. History of published
  numbers is stored by us, since the telemetry store keeps 14 days (D-029).
  The owner's direction: results are files in this repository, apart from
  `main`'s code, which the site reads when it builds (OQ-012). It needs
  platform's and site's agreement, and the details are open (OQ-025).
- **Cost.** Nothing `evals` uses may add to the budget (D-020, D-044).
- **Keys.** `evals` holds no keys of its own. No key or token value appears
  in the repository, a log or a result.
- **Thresholds.** A project's pass thresholds are part of the eval plan in
  its spec (../shared/CONVENTIONS.md), so changing one is a spec change the
  owner approves (D-019). The harness applies thresholds; it does not set
  them.
- **Contracts.** `evals` provides C-005 and consumes C-001, C-002 and C-009.
  All are Proposed. Nothing is built against an interface until it is
  recorded in ../shared/CONTRACTS.md (root rule 2).
- **Method.** Gated: this brief, then the spec, then the design, then code
  (D-019). At most two projects are in build at once (D-022). Code that is
  made public is MIT (D-040).

## What it depends on

- **platform**: the `evals` job and the `evals` command of the project
  description (C-001); the client library, its fakes, a judge on the allowed
  list and the development share (C-009); telemetry (C-002). Needs that
  platform does not meet today are written as proposals P-003 and P-004.
- **site**: a page per project that shows a result and its history, and
  agreement on how results reach it (C-005, site OQ-005, SQ-017).
- **ask-boris**: the first eval set and the first feature to run behind the
  gate. Its brief is being written at the same time; its needs are checked
  against this brief when both exist (OQ-020).

## Order of delivery

Proposed here.

1. **Run and gate.** G-1, G-2, G-7 with fixed checks only, proven on
   `ask-boris`: the gate blocks a deploy on a real eval run.
2. **Judge and allowance.** G-5 and G-6: judged cases, the judge's own
   measurement, and runs that stay within their part of the allowance.
3. **Publish.** G-3 and G-4: the result format as an Active contract and the
   eval pages on the site, with history. With this slice the presentable
   portfolio of D-023 is complete on the `evals` side.
4. **The other projects.** `odoo-copilot`, `doc-intake` and `incident-agent`
   as each reaches its build, including scoring against hidden ground truth.

## Open questions

See OPEN_QUESTIONS.md. The ones this brief depends on:

- OQ-011, OQ-025: the result format, and the details of how a result file
  is written and reaches the site.
- OQ-014, OQ-015: what happens when the share runs out mid-run, and whether
  a run can know beforehand.
- OQ-016: which model judges.
- OQ-017: what repeatability can be promised.
- OQ-020: what `ask-boris` needs first.

Answered by the owner in chat on 2026-12-04 and taken in above: OQ-010,
OQ-012, OQ-013, OQ-018, OQ-019.

## Cross-project decisions that bind this project

Full text in ../shared/DECISIONS.md; interfaces in ../shared/CONTRACTS.md.

- Its own project, holding the runner and the result format; each project
  keeps its own eval set (D-010, D-038).
- Eval runs happen in GitHub Actions and a failed run blocks the deploy
  (D-002, D-033).
- Free models only, through platform's Python client library; no call costs
  money, no provider trains on prompts (D-003, D-042, D-043, D-052, D-053).
- Eval runs draw on the development share of the daily allowance (D-048)
  and may name a model from an allowed list (D-050).
- Eval runs may send and store text because their data is synthetic or
  already published by the owner; a visitor's question is never an eval
  case (D-049).
- The site publishes every project's eval page and lives in its own
  repository (D-017, D-037).
- `site`, `ask-boris` and `evals` form the presentable portfolio, and
  `evals` is built together with `ask-boris` (D-022, D-023).
- `incident-agent`'s ground truth is never visible to the agent (D-013).

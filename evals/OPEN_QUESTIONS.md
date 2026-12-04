# Open questions: evals

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md. Questions that span projects are in
../shared/OPEN_QUESTIONS.md.

Questions marked **(owner)** need the owner's answer. The others are for the
spec to answer, or wait on another project.

## Open

- **OQ-001** (2026-12-03) What are the non-goals of this project? None have been stated.
  Note (2026-12-04): BRIEF.md now proposes a list. Resolved when the owner approves the brief.
- **OQ-005** (2026-12-03) Which kinds of scoring must the harness support (exact match, rubric, model-graded, human)?
  Note (2026-12-04): BRIEF.md G-5 proposes fixed checks first and a judge model only where no fixed check can decide, and names people scoring cases inside a gate as a non-goal. The exact list of checks is for the spec, from what `ask-boris` needs first (OQ-020).
- **OQ-008** (2026-12-03) How is the hidden ground truth for incident-agent kept away from the agent (D-013)?
  Note (2026-12-04): kept as a constraint in BRIEF.md and placed in the last delivery slice. Answered when `incident-agent` reaches its spec.
- **OQ-010** (2026-12-04) **(owner)** The root rules say every project must eventually run live on the internet. The harness runs inside CI and has no visitors. Does `evals` deploy anything of its own, or is "live" for this project the public eval pages on the site plus the public CI runs? BRIEF.md proposes the second and lists a deployed service as a non-goal.
- **OQ-011** (2026-12-04) What exactly does a result contain, and in what format? BRIEF.md says at brief level what a reader must be able to see (G-3). The schema is the result half of C-005 and is written with the spec (P-001).
- **OQ-012** (2026-12-04) **(owner, with `site` and `platform`)** Where do published results live, and how does a result get from the CI run to the site? Known facts: the site is in another repository on Vercel (D-037); the `evals` job's token can only read this repository and holds only development keys; history must be stored by us (D-029); platform's small store is for daily counts and monthly records only (D-056); Vercel's free plan allows 100 deployments a day (SQ-007); `site` asks the same from its side (site OQ-005: read at build time, or fetched live). Nothing is decided. Whatever is chosen must cost 0 (D-044).
- **OQ-013** (2026-12-04) **(owner)** How much of the development share may one eval run use? The share is 4,000 Workers AI units and 20 OpenRouter requests a day (platform SPEC.md R-048), for every project's eval runs and all other development together. Every merge that touches a project with an eval set starts a run. Without a limit per run, one large eval set can leave nothing for the next merge that day.
- **OQ-014** (2026-12-04) What happens when the share runs out in the middle of a run? Fixed already: the run fails and nothing deploys (SQ-018, platform SPEC.md R-005). Not known: whether the partial result is kept or shown anywhere; who starts the run again after the allowance resets at 00:00 UTC, since the deploy stays blocked until someone does; whether a run should check that enough share is left before it spends any (OQ-015).
- **OQ-015** (2026-12-04) Can the harness learn how much of the development share is left before it starts a run? C-009 describes refusals when the share is spent, not a way to read what remains. Asked of `platform` in P-003.
- **OQ-016** (2026-12-04) Which model judges? Known: the judge comes from a different model family than the model judged (SQ-009, approved by the owner 2026-12-03; platform SPEC.md R-021 and R-054 rest on it), and it must be on platform's allowed list, which is empty today. Not known: which model; what it costs per judged case; what happens when the feature's answer came from the fallback model, whose family may differ from the one planned for; whether one judge serves every project. No judge's quality has been measured.
- **OQ-017** (2026-12-04) What repeatability can a result promise? C-009 offers no seed and no temperature (listed under platform OQ-009 as a remaining need), and free models change without notice. Not known: how much the same eval set varies between two runs on the same commit; whether a threshold needs a margin for that; whether a case may be run more than once, which costs allowance. Sampling settings are asked of `platform` in P-003.
- **OQ-018** (2026-12-04) **(owner)** How is the judge itself checked? BRIEF.md G-5 proposes measuring it against cases whose right score is already known. Someone has to supply those known scores, and a model cannot be the source of truth for another model. Is the owner willing to label a small set by hand, once per kind of judged check, and again when the judge changes?
- **OQ-019** (2026-12-04) **(owner)** When is an eval set run again without a change to its own project? Today the `evals` job runs only for projects a change touches. Three cases are not covered: a change to the harness itself; a change to platform's model map (D-043 says the map is changed "when eval results ... call for it"); and a free model that changes on the provider's side with no commit at all. Each extra run spends allowance. Changes to the workflow are asked of `platform` in P-004.
- **OQ-020** (2026-12-04) What does `ask-boris`, the first user, need from the harness: which kinds of case (retrieval, citation, refusal), how many, and how its feature is called? Its brief is being written at the same time as this one. Checked when both briefs exist, before the spec.
- **OQ-021** (2026-12-04) Can an eval set be run before a merge? In CI, no: a pull request gets no keys (platform docs/design.md, "Keys in CI"), so a failing eval is found only after the merge. A project session never handles keys either. Not known: whether a run against platform's fakes is enough for a session writing cases, and whether the owner wants a way to start a real run by hand.
- **OQ-022** (2026-12-04) Does `evals` have an eval set and a published result of its own (root rule 5)? BRIEF.md G-5 proposes that the judge is measured and the measurement published, which would be exactly that. Whether it gates anything, and where its page sits on the site, is for the spec and `site`.
- **OQ-023** (2026-12-04) What does the site's own deploy gate (SQ-017) need from `evals`? The site's gate is written in the site's repository by its session. Not known: whether the site has an eval set of its own, or only shows other projects' results. Waits on the site's brief.
- **OQ-024** (2026-12-04) `evals/CLAUDE.md` says this project owns "the deploy gate that blocks a release when a result is below threshold". Since D-055 the workflow belongs to `platform`, and BRIEF.md says `evals` supplies the verdict, not the wiring. Should that line be reworded when the brief is approved?

## Resolved

- **OQ-002** (raised 2026-12-03, resolved 2026-12-04) Who owns each eval set: the project being evaluated, or this project?
  Answer: Each project keeps its own eval set in its own folder; `evals` holds the runner and the result format (D-038, SQ-004). Decided by the owner on 2026-12-03; recorded here on 2026-12-04.
- **OQ-003** (raised 2026-12-03, resolved 2026-12-04) What does a result contain, and in what format is it handed to site for publishing? This defines C-005.
  Answer: Not answered; replaced by two sharper questions, OQ-011 (the result format) and OQ-012 (where published results live and how they reach the site).
- **OQ-004** (raised 2026-12-03, resolved 2026-12-04) How is a deploy gate threshold set and changed, and who approves a change to it?
  Answer: A project's thresholds are part of the eval plan in its spec, and a spec is approved by the owner (../shared/CONVENTIONS.md, "SPEC.md" and "How work moves"; D-019). So a threshold is set by the project and a change to it is a spec change the owner approves. The harness applies thresholds and does not set them. Read from the conventions by the `evals` session, not a new decision.
- **OQ-006** (raised 2026-12-03, resolved 2026-12-04) If a model grades outputs, which model providers are used? Tracked as D-003.
  Answer: The same free providers as everything else, in the same order, through platform's client library: Cloudflare Workers AI, then OpenRouter's free models (D-042, D-043, D-052). Decided by the owner on 2026-12-03 and 2026-12-04. Which model judges is OQ-016.
- **OQ-007** (raised 2026-12-03, resolved 2026-12-04) How does the harness run in CI, and which CI system? See SQ-005.
  Answer: GitHub Actions (D-033), in the `evals` job of platform's `gate` workflow: once per change, on the merged commit on `main`, with development keys; the job runs the command named in the project's description and reads only its exit status (platform docs/design.md, "Eval gate"; platform OQ-023, answered by the owner on 2026-12-03).
- **OQ-009** (raised 2026-12-03, resolved 2026-12-04) Language of the harness and of any service around it? Tracked as D-001 where it is outside the AI layer.
  Answer: Python, because models are reached only through platform's client library and that library is Python only (D-053, decided by the owner on 2026-12-03). No service around the harness is proposed (OQ-010).

## Proposed changes to shared/

For the coordinating session, except P-003 and P-004, which are for
`platform` (its contract, its configuration and `.github/`, D-055).

- **P-001** (2026-12-04) File: CONTRACTS.md
  Change: split C-005, which today carries two interfaces with different consumers. Keep C-005 as "Eval run: what a project hands the harness (eval set, the way to call the feature, thresholds) and the command and exit status it gets back", provider `evals`, consumers `ask-boris`, `odoo-copilot`, `doc-intake`, `incident-agent`. Add a new entry, "Eval result: the format of a result and where published results are read", provider `evals`, consumer `site`. Both Proposed, schema location "Not yet defined" until the `evals` spec is written; the intended location is `evals/contracts/`.
  Reason: the site never runs an eval set and the projects never read the published store, so the two halves change for different reasons and become Active at different times (BRIEF.md, order of delivery, slices 1 and 3). The exit status is already fixed by platform's gate; the result format is not (OQ-011, OQ-012).
  Status: Proposed
- **P-002** (2026-12-04) File: OPEN_QUESTIONS.md (shared)
  Change: under SQ-018, note that `evals/BRIEF.md` takes it in as goal G-2 (a run that did not finish, including one refused for "limit reached" or "no capacity", ends with a failing status) and that it stays open until the `evals` spec has the requirement. Add a new cross-project question: where published eval results live and how a result gets from a CI run in this repository to the site in its own repository, at a cost of 0 (evals OQ-012, site OQ-005), for `evals`, `site` and `platform`.
  Reason: SQ-018 was raised for this project; the second question spans three projects and none can answer it alone.
  Status: Proposed
- **P-003** (2026-12-04) File: `platform/contracts/c-009-model-access.md` and `platform/config/models.yaml` (for `platform`)
  Change: record three needs of `evals` against C-009, to be answered by platform, not assumed by `evals`. (a) A judge on the allowed list: `allowed_models` is empty, so no eval run can name a judge; which model is evals OQ-016 and is not chosen yet. (b) A way to learn what is left of the development share before a run starts, or to be told up front that a run of a stated size cannot finish (evals OQ-015). (c) Sampling settings, at least temperature and a seed where a model honours one, which C-009 lists as out of scope (evals OQ-017).
  Reason: G-5 and G-6 of `evals/BRIEF.md` cannot be met without (a), and are weaker without (b) and (c). Platform already lists (c) as a remaining need under its OQ-009.
  Status: Proposed
- **P-004** (2026-12-04) File: `.github/workflows/gate.yml` (for `platform`)
  Change: none yet. Two points to settle with `platform` once the owner has answered evals OQ-012 and OQ-019: whether a change to `evals/` or to platform's model map counts every project with an eval set as touched, and whether a scheduled run exists; and how a result leaves the `evals` job, whose token is read-only today.
  Reason: the workflow belongs to `platform` (D-055), and what `evals` needs from it depends on answers not given yet.
  Status: Proposed

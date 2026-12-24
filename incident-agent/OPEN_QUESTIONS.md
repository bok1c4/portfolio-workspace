# Open questions: incident-agent

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

A line "Recommended" is the project session's recommendation to the owner.
It is not a decision. An answer is recorded in the owner's own words.

## Open

### For the spec, do not block the brief

- **OQ-004** (2026-12-03) Which faults are in the catalogue? The brief only needs the two levels of D-031; the list belongs to the spec.
- **OQ-005** (2026-12-03) How does the agent get metrics, logs and traces from platform, and is that access read-only? This is an interface for ../shared/CONTRACTS.md.
  Answered in part (2026-12-08): from Grafana Cloud, with a read-only token (D-029); the interface is C-003, Proposed, with no file yet. Still open, for C-003: which queries the agent may make, how much it may read, and how it receives the token.
- **OQ-017** (2026-12-08) How is the record of an injection kept out of what the agent can read? The injection mechanism writes its own logs and events, and the cluster's collector sends logs to the same store the agent reads. If the agent can read them, the answer is no longer hidden (D-013). For C-003 and C-004, with `platform`.
- **OQ-018** (2026-12-08) Does the output kind `answer` of C-005 (outcome, text, citations, calls) fit an investigation report, or does this project need a change to C-005? Checked when the spec is written (D-069).
- **OQ-019** (2026-12-08) How many model calls and Workers AI units does one investigation take, and how many cases fit in one eval run of 1,000 units (D-061)? Not measured. It bounds the size of the eval set.

## Resolved

- **OQ-001** (2026-12-03) What are the non-goals of this project? None were stated at initialization.
  Decided already and listed in BRIEF.md: remediation (D-014), changing the platform, the injection mechanism (D-013), the telemetry store (D-029), the eval runner (D-038), the choice of model (C-009), local models (D-027), client or employer material.
  Recommended (2026-12-08), to add: (a) real incidents and on-call use, such as paging or tickets; (b) detecting that something is wrong: the agent starts from a stated symptom and does not watch for one; (c) investigating any system outside this workspace; (d) a fault started by a visitor.
  Answer (owner, 2026-12-09): “yes” to the recommendation as presented with the brief sign-off.
- **OQ-008** (2026-12-03) What starts an investigation: an alert, a schedule, or a person? And what is the agent handed to start from?
  Recommended (2026-12-08): the agent is handed a symptom statement of the kind an alert would carry (which service, what was observed, from when) and a time window, and nothing else. The first caller is CI. Scheduled investigations follow cluster faults in OQ-016. Wiring to a real alert is left out for now.
  Answer (owner, 2026-12-09): “yes” to the recommendation as presented with the brief sign-off.
- **OQ-009** (2026-12-03) How is an investigation scored, and where are eval results published?
  Answered in part by decisions: results are published on the site as measured, with history (D-060, C-010), from runs of the shared harness (C-005), with disclosures beside them (C-016). Thresholds are those of the approved spec (D-066).
  Still open: what a report holds and what makes it right.
  Recommended (2026-12-08): a report names the faulty component and the kind of fault from a closed list, states the hypothesis and a suggested fix in plain text, and cites the telemetry behind each claim as queries a reader can run again. Scoring is by fixed checks against the hidden label (right component, right kind of fault), so the gate needs no judge at first. Some cases hold no fault, and the right report says so. A judged check on the quality of the explanation comes later, with a judge verified as D-062 asks.
  Answer (owner, 2026-12-09): “yes” to the recommendation as presented with the brief sign-off.
- **OQ-016** (2026-12-08) In what order is it delivered? D-031 names application-level faults for stage 1 and cluster-level faults for stage 2; the cluster is set up from 2026-12-09 (D-024), before this project is built (D-022).
  Recommended: (1) the target and application-level faults, with the agent and its eval set on recorded episodes; (2) cluster-level faults through Chaos Mesh, once `platform` builds its G-10; (3) scheduled investigations of fresh faults, if OQ-013 allows them.
  Answer (owner, 2026-12-09): “yes” to the recommendation as presented with the brief sign-off.

- **OQ-012** (raised 2026-12-08, resolved 2026-12-08) Which system are the faults injected into, and who owns it? "On the platform" could mean the live demos of other projects, or a target that exists only to be broken.
  Recommended: a small synthetic target application of a few services that exists only for this purpose, with synthetic traffic so that it sends telemetry (D-029 sends at request time only). No fault is ever injected into another project's demo, so their visitors and their published uptime are untouched. This project owns the target's definition, as `odoo-copilot` owns the Odoo demo's (D-015); `platform` runs it and injects into it. That would widen what this project owns and needs a decision.
  Answer (owner, in this project session's chat, 2026-12-08, to OQ-012, OQ-013 and OQ-014 asked together, each with the recommendation above): "go with recommended". The recommendation above is therefore the decision.
- **OQ-013** (raised 2026-12-08, resolved 2026-12-08) What does "runs live on the internet" mean for this project, and can a visitor start an investigation?
  What bears on it: a visitor's question may cause at most 6 counted model calls (D-047), and an investigation takes several steps; production stores no prompt or answer text (D-049), while a published investigation is text; a fault started by anyone on the internet would be a way to break things on request.
  Recommended: a visitor reads, and starts nothing. The site shows the fault catalogue, the published investigations in full (each an eval run's output: symptom, the agent's steps, its report, and the hidden label beside it) and the scores. Later, a scheduled investigation of a freshly injected fault on the cluster may be added. If so, like D-063 for `evals`, this is a stated meaning of "live", for the owner to decide.
  Answer (owner, in this project session's chat, 2026-12-08, to OQ-012, OQ-013 and OQ-014 asked together, each with the recommendation above): "go with recommended". The recommendation above is therefore the decision.
- **OQ-014** (raised 2026-12-08, resolved 2026-12-08) Does an eval run investigate a fault injected during that run, or a recorded one? The harness runs in CI when the project changes (D-061) and gates the deploy; the telemetry store keeps 14 days (D-029); the cluster runs on a best-effort basis.
  Recommended: recorded episodes for the gate. A fault is injected into the target, the telemetry of that window is exported once and kept with the eval set, and the eval run puts the agent in front of that recording through the same read-only query interface (C-003). Runs can then be repeated, do not expire after 14 days and do not depend on the cluster being up. Investigations of freshly injected faults are a separate, later step (OQ-013). The cost: a recorder and a replay of the query interface have to be built and kept true to the real one.
  Answer (owner, in this project session's chat, 2026-12-08, to OQ-012, OQ-013 and OQ-014 asked together, each with the recommendation above): "go with recommended". The recommendation above is therefore the decision.
- **OQ-010** (raised 2026-12-03, resolved 2026-12-08) Which model providers, and are local models used? Tracked as D-003 in ../shared/DECISIONS.md.
  Answer: only free hosted models, through Cloudflare AI Gateway and platform's client library; Cloudflare Workers AI first, OpenRouter's free models as fallback; no local model (D-003, D-025 to D-027, D-042, D-043, D-052, C-009). Decided by the owner, recorded in ../shared/DECISIONS.md.
- **OQ-011** (raised 2026-12-03, resolved 2026-12-08) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.
  Answer: Go (D-001). A service that calls a model is written in Python, because the model library exists only in Python (D-053). Decided by the owner, recorded in ../shared/DECISIONS.md.
- **OQ-002** (raised 2026-12-03, resolved 2026-12-03) Does the agent only investigate, or does it also remediate? Only investigation was stated.
  Answer: Investigate only; remediation is a non-goal for now (D-014). Accepted by the owner.
- **OQ-003** (raised 2026-12-03, resolved 2026-12-03) Who injects the faults, and which project owns fault injection: incident-agent or platform?
  Answer: platform injects; incident-agent owns the catalogue and labels (D-013). Accepted by the owner.
- **OQ-006** (raised 2026-12-03, resolved 2026-12-03) Logs are not in platform's stated scope (metrics and LLM tracing are). Who provides logs?
  Answer: platform provides logs (D-011). Accepted by the owner.
- **OQ-007** (raised 2026-12-03, resolved 2026-12-03) Are 'traces' the LLM traces platform provides, or distributed application traces?
  Answer: Both kinds on one platform pipeline; this project mainly reads application traces (D-012). Accepted by the owner.

## Proposed changes to shared/

- **P-001** (2026-12-08) File: DECISIONS.md
  Change: record three decisions the owner gave in the `incident-agent` session on 2026-12-08 ("go with recommended", OQ-012 to OQ-014), because they bind `platform`, `evals` and `site`. (1) Faults are injected only into a small synthetic target application that exists for this purpose, with synthetic traffic; never into another project's demo. `incident-agent` owns the target's definition, `platform` runs it and injects into it. (2) For `incident-agent`, "live" means that a visitor reads and starts nothing: the site shows the fault catalogue, the published investigations in full and the scores; a scheduled investigation of a freshly injected fault may be added later. An exception of the kind D-063 makes for `evals`. (3) The gate's eval run investigates recorded episodes: telemetry of an injected fault, exported once and kept with the eval set, read through the same read-only query interface as the live store.
  Reason: (1) widens what this project owns and what `platform` runs (compare D-015); (2) is a stated meaning of the root rule that every project runs live; (3) shapes C-003, which must be an interface a recording can stand behind, and what `evals` runs.
  Status: Proposed
- **P-002** (2026-12-08) File: CONTRACTS.md
  Change: add a Proposed entry: "Fault target definition: the services, synthetic traffic and fault switches of the target application `platform` runs for `incident-agent`". Provider `incident-agent`, consumer `platform`, schema location not yet defined. In the note for C-003, add that the same query interface is served by `incident-agent`'s replay of recorded episodes in eval runs.
  Reason: root rule 2; the target is an interface between two projects, as C-008 is for the Odoo demo (OQ-012, OQ-014).
  Status: Proposed
- **P-003** (2026-12-08) File: ARCHITECTURE.md
  Change: in the system map and "An investigation", show the fault target as the thing faults are injected into, and the eval run reading a recorded episode.
  Reason: OQ-012, OQ-014.
  Status: Proposed

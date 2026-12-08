# Brief: incident-agent

- Status: Draft, not approved
- Last updated: 2026-12-08

Written by the `incident-agent` project session on 2026-12-08 from the
decisions in ../shared/DECISIONS.md as they stand that day. It says why the
project exists and within what limits. What it must do, point by point,
belongs to SPEC.md, which is not started.

Where a point waits on the owner, it says "Open" and names the question in
OPEN_QUESTIONS.md. Nothing marked Open is assumed either way. The questions
that block approval are listed under "Open questions" at the end.

## Purpose

`incident-agent` is an agent that investigates faults injected into a
target application on the platform. Given a symptom, it reads metrics, logs and traces with read-only
access and reports a root-cause hypothesis and a suggested fix (D-014).

It exists for two reasons. It shows, with published numbers, how well an
agent on free models can find the cause of a fault when the answer is hidden
from it. And it is the piece of the portfolio that uses the platform's
telemetry and cluster for something other than hosting: the same metrics,
logs and traces every project sends are what the agent reasons over.

## Goals

- **G-1 Investigates an injected fault.** Given a fault injected on the
  platform, the agent works out what went wrong from telemetry alone.
  What it is handed to start from, and what starts it, is open (OQ-008).
- **G-2 Uses metrics, logs and traces.** It reads all three from the one
  telemetry store, Grafana Cloud, with a read-only token (D-011, D-012,
  D-029, C-003). It mainly reads application traces (D-012).
- **G-3 Reports a hypothesis and a suggested fix.** Its result is a report:
  a root-cause hypothesis and a suggested fix (D-014). What else a report
  must hold, such as the evidence behind each claim, is open (OQ-009).
- **G-4 Never knows the answer in advance.** Which fault was injected, and
  the ground-truth label for it, are never visible to the agent (D-013).
  This project owns the fault catalogue and the labels; `platform` owns the
  mechanism that injects a fault and records it (D-013, D-031, C-004).
- **G-5 Measured.** It ships with its own eval set, kept in this folder
  (D-038) and run by the shared harness (D-010, C-005). A result under the
  threshold blocks a deploy (D-033). How an investigation is scored is
  open (OQ-009). The gate's eval run investigates recorded episodes: a
  fault is injected into the target once, the telemetry of that window is
  exported and kept with the eval set, and the agent reads the recording
  through the same read-only query interface as the live store (owner,
  OQ-014). Runs can then be repeated, do not expire and do not depend on
  the cluster being up.
- **G-6 Published as measured.** Every eval result from a run on `main` is
  published on the site with its history, good or bad (D-060, C-010), with
  its disclosures beside it (C-016).
- **G-7 Live, as something to read.** A visitor reads and starts nothing
  (owner, OQ-013). The site shows the fault catalogue, the scores and
  every published investigation in full: the symptom, the agent's steps,
  its report, and the hidden label beside it. This is what "runs live"
  means for this project, a stated meaning of the kind D-063 gives
  `evals`. A scheduled investigation of a freshly injected fault on the
  cluster may be added later.
- **G-8 Explained.** Its documents let another engineer follow what was
  decided and why, including what was tried and did not work.
- **G-9 A target to break.** Faults are injected only into a small
  synthetic application of a few services that exists for this purpose,
  with synthetic traffic so that it sends telemetry. No fault is ever
  injected into another project's demo. This project owns the target's
  definition; `platform` runs it and injects into it (owner, OQ-012).

The order of delivery between application-level and cluster-level faults is
open (OQ-016).

## Non-goals

Decided:

- Remediation. The agent investigates and suggests; it changes nothing
  (D-014).
- Changing the platform, its configuration or another project's service in
  any way. Access is read-only.
- The mechanism that injects and records a fault. `platform` owns it
  (D-013, D-031).
- The telemetry store, its pipeline and what services send to it.
  `platform` owns them (D-029, C-002).
- The eval runner and the result format. `evals` owns them (D-038).
- The choice of model, the gateway, the limits and their counting.
  `platform` owns them (C-009).
- Local models, and training or fine-tuning a model (D-027).
- Client or employer code, data, schemas or incidents. Every fault is
  injected and every piece of demo data is synthetic.

- An investigation or a fault started by a visitor (owner, OQ-013).
- Faults in another project's demo (owner, OQ-012).

Proposed, waiting on the owner (OQ-001): real incidents and on-call use;
detecting that something is wrong; investigating systems outside this
workspace.

## Constraints

From shared decisions:

- **Faults are injected, never real.** An application-level switch in
  stage 1 and Chaos Mesh on the cluster in stage 2, both `platform`'s
  (D-031). Cluster faults are goal G-10 of `platform`'s brief, built when
  this project needs it; the cluster itself is set up from 2026-12-09
  (D-024).
- **Read-only.** The agent's only access to the platform is a read-only
  token for the telemetry store (D-029). It holds no key that can change
  anything.
- **Fourteen days.** The telemetry store keeps data for 14 days (D-029).
  Recorded episodes are therefore kept with the eval set, as synthetic
  data of the target (owner, OQ-014).
- **Telemetry is sent at request time only**, so that services can sleep
  (D-029). A service nobody calls sends nothing to investigate.
- **Free models only, through platform's library.** Every model call goes
  through platform's Python client library (D-003, D-025, D-026, D-053,
  C-009). No call may cost money and no provider may train on what is sent
  (D-042, D-043, D-052). The part of this project that calls a model is
  therefore written in Python (D-053); any other backend service is
  written in Go (D-001).
- **Allowances.** One eval run may use at most 1,000 Workers AI units and
  5 OpenRouter requests (D-061). If a visitor starts nothing (G-7), so the
  per-visitor limit of D-047 does not apply. An investigation takes several
  model calls; how many cases fit one eval run is not measured (OQ-019).
- **No stored text in production.** No prompt or answer text is stored in
  production; development and eval runs may store it (D-049). A published
  investigation is therefore the output of an eval run (owner, OQ-013).
- **Budget.** The whole workspace runs within the budget of D-020 and
  D-044. This project adds no paid service.
- **Hosting.** Whatever this project deploys goes through `platform`
  (C-001) and reports through the shared telemetry (C-002). Where the
  target runs, and whether the agent itself is deployed at all before
  scheduled investigations exist, is for the spec and `platform`.
- **Contracts.** C-003 (telemetry out) and C-004 (fault injection) are
  Proposed and have no file yet. Nothing is built against them until they
  are Active (D-069); this project states what it needs from them when it
  writes its spec.
- **Build order.** This project is last in the build order, and at most
  two projects besides `platform` are in the build phase at once (D-022).
- **Public documents.** Every document in this folder is a public page of
  the site (D-071). Nothing about the home server itself is written here.

This project's own:

- **Telemetry is data, not instruction.** Log lines and trace attributes
  are written by the services under investigation. The agent treats what
  it reads as evidence and never as an instruction to itself.
- **Clean room.** No client or employer code, data or schemas (root
  rule 6).

## Open questions

Block approval of this brief (each is put to the owner in chat, with a
recommendation; the answers are recorded in OPEN_QUESTIONS.md):

- OQ-001: the non-goals proposed above.
- OQ-008: what starts an investigation, and what the agent is handed.
- OQ-009: what a report holds and how an investigation is scored.
- OQ-016: the order of delivery.

Answered by the owner on 2026-12-08: OQ-012, OQ-013, OQ-014. They bind
other projects and are proposed for ../shared/ as P-001 to P-003.

Do not block the brief; they belong to the spec: OQ-004, OQ-005, OQ-017 to
OQ-019.

## Cross-project decisions that bind this project

Full text in ../shared/DECISIONS.md; interfaces in ../shared/CONTRACTS.md.

- Investigates only, with read-only access, and reports a root-cause
  hypothesis and a suggested fix. Remediation is a non-goal for now
  (D-014).
- Owns the fault catalogue and the ground-truth labels, which the agent
  itself must never see. `platform` owns the injection mechanism: an
  application-level switch in stage 1, Chaos Mesh on the cluster in
  stage 2 (D-013, D-031, C-004, Proposed).
- Metrics, logs and traces are in Grafana Cloud in both stages and are
  read with a read-only token (D-011, D-012, D-029, C-003, Proposed).
- Models are free hosted ones, called only through platform's Python
  library (D-003, D-025 to D-027, D-042, D-043, D-053, C-009, Active).
- Evals run through the shared harness and their results are published on
  the site (D-010, D-038, D-060, D-066, C-005, C-010, C-016, Active).
- Deploys go through `platform` and the gate (D-033, C-001, Active), and
  every service sends telemetry (C-002, Active).
- The cluster of stage 2 is set up from 2026-12-09 (D-002, D-024).

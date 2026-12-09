# System architecture

The system-level picture: what exists, where it runs, and what talks to what.
Each project's own design lives in that project's `docs/design.md`.

Only the coordinating session edits this file. Diagrams are Mermaid text so
they are versioned and reviewed like everything else. Every arrow between two
projects carries the ID of its entry in `CONTRACTS.md`, which gives each
entry's status.

Hosting is staged (D-002): managed free tiers first, a k3s cluster later.
Backend services outside the AI layer are written in Go (D-001); a service
that calls models is written in Python, because the model library exists
only in Python (D-053). Models are
free hosted ones reached through a gateway (D-003, D-025 to D-027). The tools
for telemetry, GitOps, fault injection, load testing and CI are chosen (D-029
to D-033).

## In plain words

Everything runs on shared hosting that `platform` defines. On it sit four AI applications, a demo
business system (Odoo) for two of them to work on, and a public site that is
the only front door. Every application reports what it is doing to one
telemetry store. Nothing is deployed unless its tests and evals pass.

## System map

```mermaid
flowchart TB
    visitor([Visitor])
    ci["CI with eval harness<br/>(evals)"]

    subgraph platform["platform: shared hosting, deploys, telemetry"]
        site["site<br/>demos and eval pages"]
        askboris["ask-boris<br/>cited answers"]
        copilot["odoo-copilot<br/>MCP server and chat UI"]
        intake["doc-intake<br/>documents to drafts"]
        incident["incident-agent<br/>investigates faults"]
        odoo[("Odoo demo<br/>synthetic data")]
        telemetry[["Telemetry<br/>metrics, logs, traces"]]
    end

    visitor --> site
    site -->|C-006| askboris
    intake -->|C-007| copilot
    copilot --> odoo
    incident -->|C-003 read only| telemetry
    ci -->|C-001 deploy on pass| platform
```

Not drawn, to keep the map readable:

- Every service sends metrics, logs and traces to telemetry (C-002).
- The site links to the chat UI of `odoo-copilot` and the review queue of
  `doc-intake`, and shows every project's eval results (C-010).
- `odoo-copilot` offers no public MCP endpoint in this version: visitors use
  its chat UI (odoo-copilot OQ-008). `doc-intake` calls its write tools
  (C-007); how it reaches them is for the two specs.
- `platform` runs the Odoo demo from the definition `odoo-copilot` owns (C-008).
- `platform` injects faults from `incident-agent`'s catalogue (C-004).
- Every AI project and `evals` call models through the gateway `platform`
  configures (C-009).
- `ask-boris` reads its index from a Postgres database with vector search
  that `platform` owns (C-011).

## Who talks to whom

| From | To | What crosses | Contract |
| --- | --- | --- | --- |
| Visitor | site | Web pages | none (public entry point) |
| site | ask-boris | A question; an answer with citations | C-006 |
| doc-intake | odoo-copilot | A request to create a draft record | C-007 |
| odoo-copilot | Odoo demo | Reads; writes only after approval | internal to odoo-copilot |
| every service | platform | Metrics, logs, traces | C-002 |
| incident-agent | platform | Read-only telemetry queries | C-003 |
| platform | incident-agent | A fault was injected, and its record | C-004 |
| every AI project | evals | An eval set to run; a pass or fail back | C-005 |
| evals | site | Results to publish | C-010 |
| ask-boris | platform | Reads and writes of its index in Postgres with vector search | C-011 |
| every project | platform | A deployable description of itself | C-001 |
| every AI project, evals | platform | A model request with its label; a response | C-009 |

## From commit to published result

```mermaid
flowchart LR
    commit[Commit] --> tests[Tests]
    tests --> evals[Eval run]
    evals --> gate{Above<br/>threshold?}
    gate -- no --> stop[Deploy blocked]
    gate -- yes --> deploy[Deploy]
    deploy --> live[Running]
    live --> telemetry[Traces and metrics]
    evals --> publish[Result published on site]
```

In stage 1 the deploy goes from GitHub Actions to Vercel and Railway (D-033).
In stage 2, what runs on the laptop cluster is deployed by GitOps (D-030).

## A write into Odoo

Anything written to Odoo goes through `odoo-copilot`, and only after a
person approved it (D-016). There are two paths.

From `doc-intake`, the reviewer's acceptance is the approval: one step for
the person, by the owner's decision of 2026-12-09 ("One step";
odoo-copilot OQ-026, doc-intake OQ-017). `odoo-copilot` shows no second
approval. It refuses a request that carries no acceptance, lets
`doc-intake`'s key reach only that tool in `doc-intake`'s own database, and
records the acceptance in the audit log as the approval. No model is called
on this path.

```mermaid
sequenceDiagram
    actor Reviewer
    participant Intake as doc-intake
    participant Copilot as odoo-copilot
    participant Odoo as Odoo demo

    Intake->>Intake: Extract structured data from document
    Intake->>Reviewer: Show extraction in review queue
    Reviewer->>Intake: Accept or correct (this is the approval)
    Intake->>Copilot: Request draft record with the acceptance (C-007)
    Copilot->>Copilot: Refuse if no acceptance
    Copilot->>Odoo: Create draft record
    Copilot->>Copilot: Write audit log entry
    Copilot->>Intake: Result
```

From `odoo-copilot`'s own chat, the agent proposes a write and the visitor
approves it on a card that shows exactly what will change, through a step
the model cannot call; the setup guide for a company's own Odoo describes a
named role instead (odoo-copilot OQ-005).

On both paths the audit log entry is kept for 30 days across the demo's
resets, without the written values, which go with the reset (odoo-copilot
OQ-006, OQ-020; D-049).

## An investigation

```mermaid
sequenceDiagram
    participant Platform as platform
    participant Agent as incident-agent
    participant Evals as evals

    Platform->>Platform: Inject a fault from the catalogue (C-004)
    Agent->>Platform: Query metrics, logs, traces (C-003)
    Agent->>Agent: Form a root-cause hypothesis
    Agent->>Evals: Report
    Evals->>Evals: Score report against hidden ground truth (C-005)
```

The agent never sees which fault was injected (D-013) and never changes the
platform (D-014).

## How work moves through the gates

```mermaid
flowchart LR
    brief[Brief<br/>why] --> spec[Spec<br/>what]
    spec --> contracts[Contracts<br/>in shared/]
    contracts --> design[Design<br/>how]
    design --> tests[Tests and evals<br/>written first]
    tests --> code[Implementation]
    code --> review[Review<br/>against spec]
    review --> deploy[Deploy<br/>evals gate it]
    deploy --> publish[Publish<br/>results on site]
```

The owner approves the brief, the spec and the design. Templates are in
`CONVENTIONS.md`.

## Working in parallel

- One session per project, writing only inside that project's repository.
- Specs for all projects can be drafted at the same time.
- Code for a consumer can start as soon as the contract it depends on is
  Active, against a fake provider.
- `platform` and `evals` come first for code, because every other project
  deploys and is measured through them.

## Where things run

Hosting is in two stages (D-002), within a budget of 0 to 5 USD a month
(D-020). The diagrams above hold for both stages: `platform` is whatever the
projects deploy onto, and the contracts do not change between stages.

| Piece | Stage 1: managed free tiers | Stage 2: added later |
| --- | --- | --- |
| site and chat UIs | Vercel | unchanged |
| Backend services | Railway | may move onto the cluster |
| Postgres and vector search | Neon | unchanged |
| CI and eval runs | GitHub Actions | unchanged |
| Odoo demo | Not running until `odoo-copilot` is built | Single-node k3s on the owner's old laptop, used as a home server |
| Fault injection | Application level | Cluster level |
| Deploys | GitHub Actions to Vercel and Railway, after the gate | GitOps on the cluster, for what runs there |
| Model gateway | Cloudflare AI Gateway, one for development and one for production | unchanged |
| Daily counts and monthly records | Cloudflare D1 | unchanged |

Free-tier limits were checked on 2026-12-03 (SQ-007); whether the workloads
fit is still open. Telemetry is stored in Grafana Cloud in both stages
(D-029). Model calls go through Cloudflare AI Gateway (D-025). The laptop is
reached through a Cloudflare Tunnel (D-035), and the cluster is set up from
2026-12-09, before `odoo-copilot` is built (D-024; platform S-14 and
`platform/docs/design-stage-2.md`). Where the `odoo-copilot` and `doc-intake`
backends run is open (SQ-016).

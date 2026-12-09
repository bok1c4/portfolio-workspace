# portfolio-workspace

Seven projects built spec-first: a shared platform, an eval harness, the portfolio site and AI agents. Every decision is public.

`ai-systems` · `Python` `Go` `PostgreSQL` · [bok1c4.com](https://bok1c4.com/projects)

Seven projects that together form a public AI engineering portfolio: a shared
platform, a shared eval harness, a public site, and four AI applications that
run on them. Everything here is built spec-first, runs on free tiers, and
publishes its own eval results.

This repository is the whole workspace. Each project is a folder. The
documents that explain why and how each thing was built sit next to the code
they describe, and are part of what the portfolio shows.

> **State on 2026-12-09.** `ask-boris` is live at
> [bok1c4.com/ask](https://bok1c4.com/ask) since 2026-12-09, on its fixed
> checks, and its eval results are published. `platform` runs production on
> Railway and Neon, with the limits enforced in its own count store. `site`
> is live from its own repository. `evals` runs every eval set in the gate
> and publishes each result; its judge is not verified yet, so no judged
> check counts. `odoo-copilot` is being built from its approved design, and
> `doc-intake` has an approved spec. The single-node cluster for the Odoo
> demo is designed and not set up yet. The table under [Status](#status) is
> kept current.

## What is in here

| Folder | What it is |
| --- | --- |
| [`platform/`](platform/) | Shared infrastructure: the deploy path, model access through one gateway, limits, telemetry. Everything else deploys onto it. |
| [`evals/`](evals/) | Shared eval harness: runs each project's eval set in CI, blocks a deploy on a failed run, and produces the results that get published. |
| [`site/`](site/) | The public portfolio site: the single entry point, with each project's demo, eval page, and architecture and decisions page. Its code lives in its own repository; this folder holds its brief, spec and design. |
| [`ask-boris/`](ask-boris/) | A retrieval agent on the site that answers questions about the owner's work, with a citation for every claim. |
| [`odoo-copilot/`](odoo-copilot/) | An MCP server and chat UI that lets an agent query and act on a demo Odoo instance: read-only by default, approval before any write, and an audit log. |
| [`doc-intake/`](doc-intake/) | Documents (PDFs and scans) turned into structured data and then draft Odoo records, with a human review queue and accuracy metrics. |
| [`incident-agent/`](incident-agent/) | An agent that investigates injected faults on the platform using metrics, logs and traces. |
| [`shared/`](shared/) | What more than one project depends on: the architecture, the contracts between projects, the decision log, open questions and conventions. |

## How it fits together

```mermaid
flowchart TB
    visitor([Visitor])
    ci["CI with eval harness<br/>(evals)"]

    subgraph platform["platform: deploys, model access, telemetry"]
        site["site<br/>demos and eval pages"]
        askboris["ask-boris<br/>cited answers"]
        copilot["odoo-copilot<br/>MCP server and chat UI"]
        intake["doc-intake<br/>documents to drafts"]
        incident["incident-agent<br/>investigates faults"]
        odoo[("Odoo demo<br/>synthetic data")]
        telemetry[["Telemetry<br/>metrics, logs, traces"]]
    end

    visitor --> site
    site --> askboris
    intake --> copilot
    copilot --> odoo
    incident -->|read only| telemetry
    ci -->|deploy on pass| platform
```

In plain words:

- A visitor only ever meets the **site**. Each demo is reached from it.
- Every AI project calls a model through **one client library** that
  `platform` provides. The library applies the limits and picks the model.
- Every service reports what it does to **one telemetry store**.
- Nothing is deployed unless its **tests and its eval run pass**.

The full picture, with every interface named, is in
[`shared/ARCHITECTURE.md`](shared/ARCHITECTURE.md).

## Design choices worth knowing

These are the decisions that shape everything else. Each links to its entry
in the [decision log](shared/DECISIONS.md), which gives the reasoning.

| Choice | What it means | Decision |
| --- | --- | --- |
| Free models only | Every model call goes through Cloudflare AI Gateway to a free model. A request is labelled simple, medium or hard and routed to a model for that label. No call may cost money, and no provider may train on what is sent. | D-025, D-042, D-043, D-052 |
| Limits enforced by us | Each visitor gets 10 questions a day across all demos. Of each day's 10,000 free model units, development and its eval runs may use 7,000 and production 3,000, while most of the work is still being built. When a limit is reached the visitor is told so plainly. | D-047, D-048 |
| No stored conversations | Production stores no prompt or answer text in a database, a log or telemetry. One exception is decided and switched off: `ask-boris` may keep a visitor's question for 14 days, for the owner alone to read, and only while the site's privacy page says so. | D-049 |
| Managed free tiers first | Vercel for the site, Railway for backends that sleep when idle and keep no state, Neon for Postgres and vector search, GitHub Actions for CI. A single-node cluster for the Odoo demo comes next, before `odoo-copilot` goes live. | D-002, D-024, D-041 |
| A budget of 0 to 5 USD a month | The whole workspace runs inside it. | D-020, D-044 |
| Evals gate deploys | Every AI feature ships with an eval set. A failed or unfinished eval run blocks the deploy, and every result is published as measured, good or bad. | D-033, D-060 |
| Clean room | No client or employer code, data or schemas. Demo data is synthetic. | Root rule 6 |

## How work is done here

Work is spec-driven. Each step needs the one before it approved by the owner.

| Step | Document | Answers |
| --- | --- | --- |
| 1 | `BRIEF.md` | Why are we building this, and within what limits? |
| 2 | `SPEC.md` | What must it do, stated so each point can be checked? |
| 3 | `docs/design.md` | How will it be built? |
| 4 | Tests and eval cases | Does it do what the spec says? Written before the code. |
| 5 | Code | |

Three rules keep the projects from drifting apart:

- **Traceability.** Every requirement has an ID. Every test and eval case
  names the requirement it proves. Code with no requirement behind it is not
  written; when behaviour must change, the spec changes first.
- **Contracts first.** No interface between two projects exists until it is
  recorded in [`shared/CONTRACTS.md`](shared/CONTRACTS.md).
- **Unknowns are written down.** Anything not known goes into an
  `OPEN_QUESTIONS.md` file as a numbered question. It is never assumed.

The projects are built with AI coding agents, one session per project. A
project session writes only inside its own folder; a coordinating session
owns `shared/` and the root files. The rules those sessions follow are in
[`CLAUDE.md`](CLAUDE.md), and the formats in
[`shared/CONVENTIONS.md`](shared/CONVENTIONS.md).

## Finding your way around

Every project folder has the same skeleton:

```
<project>/
├── CLAUDE.md            purpose and boundaries of the project
├── BRIEF.md             why: goals, non-goals, constraints
├── SPEC.md              what: numbered, testable requirements
├── STATUS.md            current phase and what is approved
├── CHANGELOG.md         what changed and when
├── OPEN_QUESTIONS.md    unknowns, and proposed changes to shared/
└── docs/
    ├── design.md        how: written only after the spec is approved
    └── adr/             architecture decision records
```

| If you want to know | Read |
| --- | --- |
| How the projects fit together | [`shared/ARCHITECTURE.md`](shared/ARCHITECTURE.md) |
| Why something was decided | [`shared/DECISIONS.md`](shared/DECISIONS.md), then the project's `docs/adr/` |
| What one project promises another | [`shared/CONTRACTS.md`](shared/CONTRACTS.md) |
| What is still unknown | [`shared/OPEN_QUESTIONS.md`](shared/OPEN_QUESTIONS.md) and each project's `OPEN_QUESTIONS.md` |
| Where a project stands today | Its `STATUS.md` |
| The most complete example of the method | [`platform/`](platform/): brief, spec, design, ten decision records, and the code built from them |

## Status

| Project | Brief | Spec | Design | Code | Live |
| --- | --- | --- | --- | --- | --- |
| `platform` | Approved | Approved | Approved | In progress | Production, stage 1 |
| `evals` | Approved | Approved | Approved | In progress | In the gate; results published |
| `ask-boris` | Approved | Approved | Approved | In progress | [bok1c4.com/ask](https://bok1c4.com/ask) |
| `site` | Approved | Approved | Approved | In progress | [bok1c4.com](https://bok1c4.com) |
| `odoo-copilot` | Approved | Approved | Approved | In progress | |
| `doc-intake` | Approved | Approved | | | |
| `incident-agent` | Draft | | | | |

The build order is a minimal `platform`, then `ask-boris` together with
`evals`, then the other three. `site`, `ask-boris` and `evals` are the set
that makes the portfolio presentable on its own.

## Running the checks

Every pull request runs the `gate` workflow in
[`.github/workflows/`](.github/workflows/): tests for each project that
changed, a scan for keys, and document checks. `main` is protected by it.

The code that exists today is in `platform/`, `evals/`, `ask-boris/` and
`odoo-copilot/`.
Each has a test command that runs locally with no key and no account,
against fakes. The commands install pinned packages from the public
package index first:

```bash
platform/scripts/test.sh
```

```bash
evals/bin/test.sh
```

```bash
ask-boris/scripts/test.sh
```

```bash
odoo-copilot/scripts/test.sh
```

## Licence

[MIT](LICENSE).

# Portfolio workspace: coordination root

This file holds the rules every session in this workspace follows. Each project
folder has its own CLAUDE.md that adds the project's purpose and boundaries and
points back here.

## Context

The owner is a backend-focused full-stack developer (Python, Go, PostgreSQL,
React/Next.js) building a public portfolio aimed at AI engineer and forward
deployed engineer roles.

Every project must eventually:

- run live on the internet,
- publish its own eval results and metrics,
- be documented well enough that another engineer can follow the decisions.

The projects share infrastructure and an eval harness, so they need common
conventions and explicit contracts between them.

## Projects

| Folder | Purpose |
| --- | --- |
| `platform/` | Shared infrastructure: hosting, deploys, load testing, metrics, logs, tracing (application and LLM). Managed free tiers first, a k3s cluster with GitOps in a later stage. Everything else deploys onto it. |
| `evals/` | Shared eval harness: runs each project's eval set in CI, gates deploys on the result, and produces the results that get published. |
| `site/` | Public portfolio site: the single entry point, hosting each project's demo, eval page, and architecture and decisions page. |
| `ask-boris/` | RAG agent on the portfolio site answering questions about the owner's work, with citations and published evals. |
| `odoo-copilot/` | MCP server and chat UI that lets an agent query and act on a demo Odoo instance: read-only by default, approval before writes, audit log. |
| `doc-intake/` | Documents (PDF/scans) to structured data to draft Odoo records, with a human review queue and accuracy metrics. |
| `incident-agent/` | Agent that investigates injected faults on the platform using metrics, logs and traces. |

How they fit together, with diagrams: `shared/ARCHITECTURE.md`.

## Workspace layout

```
.                             one git repository, portfolio-workspace (D-021, D-057)
├── .github/                  CI definitions (owned by platform, D-055)
├── LICENSE                   MIT (D-040)
├── CLAUDE.md                 this file (owned by the coordinating session)
├── platform/
├── evals/
├── site/
├── ask-boris/
├── odoo-copilot/
├── doc-intake/
├── incident-agent/
└── shared/                   anything more than one project depends on
    ├── ARCHITECTURE.md       system-level picture, diagrams as Mermaid text
    ├── CONTRACTS.md          register of interfaces between projects
    ├── DECISIONS.md          cross-project decision log
    ├── OPEN_QUESTIONS.md     unknowns that span more than one project
    └── CONVENTIONS.md        commit format, branch naming, doc templates, ADR template
```

Every project folder has the same skeleton:

```
<project>/
├── CLAUDE.md                 purpose, boundaries, pointer to this file
├── BRIEF.md                  why: goals, non-goals, constraints
├── SPEC.md                   what: numbered, testable requirements
├── STATUS.md                 current phase and what is approved
├── CHANGELOG.md              what changed and when
├── OPEN_QUESTIONS.md         unknowns, and proposed changes to shared/
└── docs/
    ├── design.md             how: written only after the spec is approved
    └── adr/                  architecture decision records
```

## Session types

- **Coordinating session**: works at this root. Owns this file and everything
  in `shared/`. Does not write plans, designs or application code for a project.
- **Project session**: works inside exactly one project folder.

## Rules

1. **Write scope.** A project session writes only inside its own folder. A
   change to anything in `shared/` is proposed in that project's
   `OPEN_QUESTIONS.md` and made by the coordinating session. One exception:
   `.github/` at the repository root belongs to `platform`, and the platform
   session writes there (D-055).
2. **Contracts first.** No interface between two projects exists until it is
   recorded in `shared/CONTRACTS.md`. An entry with status Proposed is not yet
   an interface a consumer builds against. The register says when an entry
   becomes Active and what its provider may build before that (D-069).
3. **Gates.** Work is spec-driven: brief, then spec, then design, then code.
   No spec before an approved brief. No design before an approved spec. No
   code before an approved design document. Only the owner approves a gate.
4. **Traceability.** Every requirement in a spec has an ID and acceptance
   criteria. Every test and eval case names the requirement it proves. Code
   with no requirement behind it does not get written. When behaviour must
   change, the spec changes first.
5. **Evals.** Every AI feature ships with an eval set and a published result.
6. **Clean room.** No client or employer code, data, or schemas. Demo data is
   synthetic.
7. **Unknowns.** Unknowns are written down as open questions, never assumed.

## Where to look

- How the projects fit together: `shared/ARCHITECTURE.md`
- Cross-project decisions, including the ones still undecided: `shared/DECISIONS.md`
- Interfaces between projects: `shared/CONTRACTS.md`
- Unknowns that span projects: `shared/OPEN_QUESTIONS.md`
- Commit format, branch naming, document, spec and ADR templates: `shared/CONVENTIONS.md`
- A project's unknowns and its proposals for `shared/`: `<project>/OPEN_QUESTIONS.md`

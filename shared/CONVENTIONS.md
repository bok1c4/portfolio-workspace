# Conventions

Applies to every project in the workspace. Only the coordinating session
edits this file. Accepted by the owner on 2026-12-03 (D-007, D-008, D-019).

## How work moves

Spec-driven, in this order. Each step needs the previous one approved.

| Step | Document | Answers | Approved by |
| --- | --- | --- | --- |
| 1 | `BRIEF.md` | Why are we building this, and within what limits? | Owner |
| 2 | `SPEC.md` | What must it do, stated so each point can be checked? | Owner |
| 3 | `docs/design.md` | How will it be built? | Owner |
| 4 | Tests and eval cases | Does it do what the spec says? Written before the code. | Review |
| 5 | Code | | Review against the spec |

Approval is recorded as a `Status: Approved YYYY-MM-DD` line in the document
and a `Decided:` line in the project's `CHANGELOG.md`, written only after the
owner approves in chat.

### Traceability

- Every requirement has an ID (`R-NNN`) and at least one acceptance criterion.
- Every test and eval case names the requirement it proves, in its name or a
  comment: `test_r012_write_requires_approval`.
- A requirement with no test or eval case is not done.
- Code that no requirement asks for is not written. If it is needed, the spec
  changes first, and is approved again.
- Each spec ends with a traceability table that is kept current.

## Commit format

[Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<optional scope>): <summary>

<optional body: what changed and why>

<optional footer: Refs: R-012, OQ-004, ADR-0002, D-001, C-003>
```

- Types: `feat`, `fix`, `docs`, `spec`, `refactor`, `test`, `eval`, `chore`,
  `ci`, `build`, `perf`.
- `spec` is for changes to `SPEC.md`. `eval` is for changes to eval sets, eval
  code or published eval results.
- Summary: imperative mood, lower case, no trailing full stop, 72 characters
  at most.
- One logical change per commit, inside one project folder.
- Scope is the project folder name: `feat(odoo-copilot): ...`, `docs(shared): ...`.
- A `feat` or `fix` commit names the requirement it implements in the footer.

## Branch naming

- Default branch: `main`.
- Work branches: `<type>/<short-kebab-description>`, using the commit types
  above. Examples: `spec/approval-flow`, `feat/review-queue`.
- A work branch changes files in one project folder only. A `platform`
  branch may also change `.github/` (D-055).

## Diagrams

Diagrams are Mermaid text inside Markdown files, never images, so they are
versioned and reviewed. The system-level diagrams are in `ARCHITECTURE.md`.
Each project's `docs/design.md` has at least a component diagram and a
sequence diagram for its main flow.

## Document templates

### BRIEF.md

```markdown
# Brief: <project>

- Status: Draft, not approved | Approved YYYY-MM-DD
- Last updated: YYYY-MM-DD

## Purpose
## Goals
## Non-goals
## Constraints
## Open questions
```

### SPEC.md

Written only after the brief is approved. It says what the system does, never
how. No technology names unless the brief or a decision fixes them.

```markdown
# Spec: <project>

- Status: Not started | Draft, not approved | Approved YYYY-MM-DD
- Brief: approved YYYY-MM-DD
- Last updated: YYYY-MM-DD

## Scope

What this spec covers and what it leaves out, in a few sentences, taken from
the brief.

## Actors

Who or what uses the system: people, other projects, scheduled jobs.

## Glossary

Terms used below, each defined once.

## Functional requirements

### R-001: <short name>

- Requirement: The system shall <one behaviour>.
- Why: <the goal in the brief this serves>
- Acceptance:
  - Given <starting state>, when <action>, then <observable result>.
  - Given <edge case>, when <action>, then <observable result>.
- Verified by: test | eval | both

## Quality requirements

Measurable limits, each with an ID in the same series: latency, cost per
request, availability, accuracy thresholds.

### R-0NN: <short name>

- Requirement: <metric> shall be <threshold> measured by <method>.
- Acceptance: <how the number is produced and where it is published>
- Verified by: eval | load test | monitoring

## Safety and data requirements

What the system must never do, and what data it may hold. Same ID series.

## Interfaces

Each interface to another project, with its C-NNN from shared/CONTRACTS.md and
whether this project provides or consumes it. No schema here; the schema lives
at the location the register names.

## Eval plan

For each AI feature: what the eval set contains, how many cases, how a case is
scored, the pass threshold that gates a deploy, and where results are
published.

A project whose eval set is run by the shared harness lists the thresholds
in force under a heading "Thresholds in force", in exactly one table
directly under it, in this form, one row for each requirement that has
eval cases. The harness reads it and refuses an eval set whose
thresholds differ (D-066):

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-NNN | 8 | 7 |

The cells hold a bare requirement ID and bare numbers. A threshold that
applies only from a later stage is kept in a separate table outside this
one, and comes into force by a spec change the owner approves. Cases that
must pass are marked in the eval set, not in this table.

## Out of scope

Things a reader might expect that this spec deliberately excludes.

## Traceability

| Requirement | Test or eval case | Status |
| --- | --- | --- |

## Open questions
```

Rules for requirements:

- One behaviour per requirement. If it contains "and", split it.
- Written so a stranger could tell whether it is met.
- IDs are never reused or renumbered. A removed requirement stays, marked
  Removed, with the date.

### Design document (`docs/design.md`)

Written only after the spec is approved. No code before it is approved.

```markdown
# Design: <project>

- Status: Draft, not approved | Approved YYYY-MM-DD
- Spec: approved YYYY-MM-DD
- Last updated: YYYY-MM-DD

## Summary
## Components (with a Mermaid component diagram)
## Main flows (with a Mermaid sequence diagram for each)
## How each requirement is met (R-NNN to component)
## Interfaces to other projects (each with its C-NNN)
## Data (synthetic demo data only)
## Test strategy (unit, integration, contract, eval)
## Deployment and operations
## Risks
## Task breakdown (small tasks, each naming its requirements)
## Open questions
```

### STATUS.md

```markdown
# Status: <project>

- Last updated: YYYY-MM-DD
- Phase: Initialized | Brief | Spec | Design | Build | Live

| Gate | State |
| --- | --- |
| Brief | |
| Spec | |
| Design document | |
| Code | |
| Eval set and published result | |
| Live deployment | |

## Now
## Next
## Blocked on
```

The site reads the `Phase:` line and the gate table to show each project's
status on its public page (D-064). The `Phase:` value is therefore exactly
one of the six words above, and the gate table keeps its six rows in this
order. Everything in a project's documents may appear on a public page.

### The root README's table of projects

The table under "What is in here" in the root `README.md` keeps one row
for each project folder, with the folder's name in the first cell and one
sentence saying what the project is in the second. The site shows that
sentence on its list of projects (site SPEC.md R-003), so a changed row
changes a public page. The row for `shared/` stays; the site does not read
it. Only the coordinating session edits the README.

### CHANGELOG.md

Newest first, one section per date. Each line starts with one of Added,
Changed, Fixed, Removed, Decided.

```markdown
## YYYY-MM-DD

- Added: <what>
```

### OPEN_QUESTIONS.md

```markdown
## Open
- **OQ-NNN** (YYYY-MM-DD) <question>

## Resolved
- **OQ-NNN** (raised YYYY-MM-DD, resolved YYYY-MM-DD) <question>
  Answer: <answer, and who gave it>

## Proposed changes to shared/
- **P-NNN** (YYYY-MM-DD) File: <ARCHITECTURE.md | CONTRACTS.md | DECISIONS.md | CONVENTIONS.md>
  Change: <what should change>
  Reason: <why>
  Status: Proposed | Applied YYYY-MM-DD | Declined YYYY-MM-DD
```

IDs are per project and never reused. Questions move to Resolved; they are not
deleted. A question that spans projects is moved to `shared/OPEN_QUESTIONS.md`
by the coordinating session and linked from the project file.

## ADR template

One file per decision in `docs/adr/`, named `NNNN-short-kebab-title.md`,
numbered from `0001` per project. An accepted ADR is not edited; it is
superseded by a new one.

```markdown
# ADR-NNNN: <title>

- Status: Proposed | Accepted | Superseded by ADR-NNNN
- Date: YYYY-MM-DD
- Related: <R-NNN, OQ-NNN, D-NNN, C-NNN, or none>

## Context

What forces the decision, and what constraints apply.

## Decision

What was decided, stated in one or two sentences.

## Alternatives considered

Each alternative and why it was not chosen.

## Consequences

What becomes easier, what becomes harder, and what must be revisited later.
```

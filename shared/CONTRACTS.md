# Contracts register

The register of interfaces between projects. No interface between two projects
exists until it is recorded here.

Only the coordinating session edits this file. A project session proposes an
entry or a change in its own `OPEN_QUESTIONS.md` under "Proposed changes to
shared/".

An entry with status **Proposed** names an interface the architecture expects.
It is not yet something to build against: it becomes **Active** only when its
schema exists at the stated location and both sides' specs refer to it.

## Register

| ID | Interface | Provider | Consumer(s) | Schema location | Status | Recorded |
| --- | --- | --- | --- | --- | --- | --- |
| C-001 | Deployment: how a project describes itself so GitOps can deploy it | platform | evals, site, ask-boris, odoo-copilot, doc-intake, incident-agent | Not yet defined | Proposed | 2026-12-03 |
| C-002 | Telemetry in: how a service sends metrics, logs and traces | platform | site, ask-boris, odoo-copilot, doc-intake, incident-agent | Not yet defined | Proposed | 2026-12-03 |
| C-003 | Telemetry out: read-only query access to metrics, logs and traces | platform | incident-agent | Not yet defined | Proposed | 2026-12-03 |
| C-004 | Fault injection: how a fault from the catalogue is triggered and recorded | platform | incident-agent | Not yet defined | Proposed | 2026-12-03 |
| C-005 | Eval run and result format: how an eval set is run and what a result looks like | evals | ask-boris, odoo-copilot, doc-intake, incident-agent, site | Not yet defined | Proposed | 2026-12-03 |
| C-006 | Question answering: a question in, an answer with citations out | ask-boris | site | Not yet defined | Proposed | 2026-12-03 |
| C-007 | Draft record creation through the MCP server's write tools | odoo-copilot | doc-intake | Not yet defined | Proposed | 2026-12-03 |
| C-008 | Odoo demo definition: version, modules, seed data and reset job to run | odoo-copilot | platform | Not yet defined | Proposed | 2026-12-03 |
| C-009 | Model access: how a service calls a model through the gateway, including the request's label and the limits that apply | platform | ask-boris, odoo-copilot, doc-intake, incident-agent, evals | Not yet defined | Proposed | 2026-12-03 |

## Column guide

- **ID**: `C-NNN`, assigned in order, never reused.
- **Interface**: one line naming what crosses the boundary.
- **Provider**: the project that implements and owns the interface.
- **Consumer(s)**: the projects that depend on it.
- **Schema location**: path to the schema or spec that defines it, inside the
  provider's repository.
- **Status**: Proposed, Active, Deprecated or Removed.
- **Recorded**: date the entry was added (YYYY-MM-DD).

## Working against a contract

Once a contract is Active, the provider and each consumer run the same contract
tests against the schema. A consumer builds against a fake provider that
satisfies the schema, so neither side waits for the other.

# Cross-project decision log

Decisions that affect more than one project. Decisions local to one project go
in that project's `docs/adr/`.

Only the coordinating session edits this file. A project session proposes a
decision or a change in its own `OPEN_QUESTIONS.md` under "Proposed changes to
shared/". An undecided entry must not be assumed either way.

## Undecided

| ID | Decision | Options stated | Recorded |
| --- | --- | --- | --- |
| D-001 | Language for backend services outside the AI layer | Go or Rust | 2026-12-03 |
| D-003 | Model providers, and whether local models are used | None stated | 2026-12-03 |

## Decided

All entries below were proposed by the coordinating session and accepted by
the owner in chat on 2026-12-03.

| ID | Decision | Outcome |
| --- | --- | --- |
| D-004 | Whether doc-intake and odoo-copilot share one Odoo demo instance | One Odoo instance, with a separate database per project, so doc-intake drafts stay out of odoo-copilot's evals. |
| D-005 | Whether the workspace root is a repository | Yes. It holds only the root `CLAUDE.md` and `.gitignore`; project folders and `shared/` are ignored there and stay separate repositories. Superseded by D-021. |
| D-006 | Initial state of each repository | One initial commit per repository. `docs/adr/` holds a `.gitkeep` so the folder survives a clone. |
| D-007 | Commit, branch and ADR conventions | As written in `CONVENTIONS.md`: Conventional Commits with an `eval` type, `<type>/<description>` branches off `main`, ADRs named `NNNN-short-title.md`. |
| D-008 | How approval of a gate is recorded | A `Status: Approved YYYY-MM-DD` line in the document plus a `Decided:` line in the project's `CHANGELOG.md`, written only after the owner approves in chat. The design document lives at `docs/design.md`. |
| D-009 | Where cross-project questions are kept | `shared/OPEN_QUESTIONS.md`. Project files link to it instead of repeating the question. |
| D-010 | Where the eval harness lives | Its own project, `evals/`. |
| D-011 | Who provides logs | `platform` provides log aggregation alongside metrics. |
| D-012 | What "traces" means | `platform` owns one tracing pipeline carrying application traces and LLM traces. `incident-agent` mainly reads application traces. |
| D-013 | Who owns fault injection | Split. `platform` owns the mechanism. `incident-agent` owns the fault catalogue and the ground-truth labels, which the agent itself must never see. |
| D-014 | Whether incident-agent remediates | No. It investigates with read-only access and reports a root-cause hypothesis and a suggested fix. Remediation is a non-goal for now. |
| D-015 | Who owns the Odoo demo instance | `platform` runs it. `odoo-copilot` owns its definition (version, modules, seed data, reset job). `doc-intake` uses it only through `odoo-copilot`. |
| D-016 | How doc-intake writes to Odoo | Through `odoo-copilot`'s MCP server, never directly. One write path, one approval step, one audit log. |
| D-017 | Who owns the portfolio site | Its own project, `site/`. It publishes every project's eval page; `ask-boris` plugs into it through a contract. |
| D-018 | What platform publishes, having no AI feature | The evals rule does not apply to it. It publishes load-test results, uptime and cost. |
| D-019 | Development method | Spec-driven. Gate order is brief, spec, design, code. Requirements carry IDs, and tests and eval cases name the requirement they prove. |
| D-020 | Running budget | Stated by the owner on 2026-12-03: between free and 5 USD per month in total. A Railway Hobby plan is already paid for; Supabase, Vercel and other free tiers may be used. This constrains D-003, which stays undecided. |
| D-002 | Hosting provider and cluster size | Decided by the owner on 2026-12-03, in two stages. Stage 1: managed free tiers, with Vercel for the site and chat UIs, Railway for backend services, Supabase for Postgres and vector search, and GitHub Actions for CI and eval runs. Stage 2, later: a single-node k3s cluster with GitOps on the owner's old laptop used as a home server, for the Odoo demo and cluster-level fault injection. The public site stays on stage 1 hosting so it is up when the laptop is not. The laptop's capacity and how it is reached from the internet are open (SQ-008). Free-tier limits are unverified (SQ-007). |
| D-021 | Repository layout | Decided by the owner on 2026-12-03: one private GitHub repository, `portfolio-workspace`, holds the whole workspace, so work can continue from another machine with one clone. Each project is a folder in it. A project can be split into its own public repository later. Supersedes D-005; D-006 becomes one initial commit. |

## Column guide

- **ID**: `D-NNN`, assigned in order, never reused.
- **Options stated**: only options the owner has named.
- **Outcome**: the decision in one or two sentences. A decision that is later
  replaced stays in the table, marked "Superseded by D-NNN".

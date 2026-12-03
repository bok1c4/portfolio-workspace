# Cross-project decision log

Decisions that affect more than one project. Decisions local to one project go
in that project's `docs/adr/`.

Only the coordinating session edits this file. A project session proposes a
decision or a change in its own `OPEN_QUESTIONS.md` under "Proposed changes to
shared/". An undecided entry must not be assumed either way.

## Undecided

None.

## Decided

All entries below were proposed by the coordinating session and accepted by
the owner in chat on 2026-12-03, unless the entry says otherwise.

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
| D-022 | Build order, and how many projects are in the build phase at once | Decided by the owner on 2026-12-03: a minimal `platform`, then `ask-boris` together with `evals`, then `odoo-copilot`, `doc-intake`, `incident-agent`. At most two projects are in the build phase at once. |
| D-023 | Which projects form a presentable portfolio if work stops early | Decided by the owner on 2026-12-03: `site`, `ask-boris` and `evals`. The target date is open (SQ-011). |
| D-024 | What triggers stage 2 of D-002 | Decided by the owner on 2026-12-03: the laptop cluster is set up when `odoo-copilot` starts. Until then everything runs on stage 1 hosting. |
| D-003 | Model providers, and whether local models are used | Decided by the owner on 2026-12-03, in part: only free models are used, reached through an LLM gateway that routes each request to a specific free model according to the complexity of the prompt. Which providers, which gateway, how complexity is judged, and whether a local model is included are open (SQ-009). |
| D-001 | Language for backend services outside the AI layer | Decided by the owner on 2026-12-03: Go. It was one of the two options the owner named, and it holds far less memory when idle than Python, which matters under D-041. |
| D-025 | LLM gateway | Decided by the owner on 2026-12-03: Cloudflare AI Gateway, hosted, so it uses no memory on Railway. It handles fallback between providers and usage limits per key. If routing by label is not on its free plan (not yet checked), the open-source Portkey gateway on Cloudflare Workers is used instead. |
| D-026 | How prompt complexity is judged | Decided by the owner on 2026-12-03: a small rule-based check in a shared client library labels each request simple, medium or hard, and the gateway maps the label to a model. The gateway cannot read the prompt itself. |
| D-027 | Which model providers | Decided by the owner on 2026-12-03: Groq, OpenRouter free models, Cloudflare Workers AI and SambaNova. Public demos do not depend on Google Gemini, whose free tier trains on what is sent and may not be offered to users in the EEA, the UK or Switzerland. The model for each label is set once the real quotas are known (SQ-009). No local model is planned. |
| D-028 | Embedding model | Decided by the owner on 2026-12-03: one model for the whole workspace, bge-m3 on Cloudflare Workers AI, because changing it means rebuilding every index. |
| D-029 | Telemetry store and instrumentation | Decided by the owner on 2026-12-03: Grafana Cloud free plan for metrics, logs and traces, fed by OpenTelemetry. LLM traces travel in the same pipeline, with no separate tool; cost per call is computed by us. Data is sent at request time only, so services can sleep. `incident-agent` reads it with a read-only token. In stage 2, Grafana Alloy on the cluster sends to the same account. History of published numbers is stored by us, since Grafana keeps 14 days. |
| D-030 | GitOps and secrets on the cluster | Decided by the owner on 2026-12-03: Argo CD, single instance, with Sealed Secrets, whose key is backed up outside the cluster. |
| D-031 | Fault injection mechanism | Decided by the owner on 2026-12-03: an application-level switch in stage 1, and Chaos Mesh on the cluster in stage 2. Ownership is unchanged (D-013). |
| D-032 | Load testing and uptime | Decided by the owner on 2026-12-03: k6 run in GitHub Actions, publishing its report. UptimeRobot free plan watches only the Vercel site; Railway services are probed by a low-frequency GitHub Actions job, because a five-minute ping would keep them awake. |
| D-033 | CI and the deploy gate | Decided by the owner on 2026-12-03: GitHub Actions. A failed test or eval run blocks the deploy: Railway through its "Wait for CI" setting, Vercel by deploying from the workflow with automatic deploys from Git turned off. |
| D-034 | Operating system of the laptop server | Decided by the owner on 2026-12-03: Ubuntu Server 26.04 LTS with automatic security updates. |
| D-035 | How the laptop is reached from the internet | Decided by the owner on 2026-12-03: Cloudflare Tunnel, run inside the cluster, which opens no port on the home network. On the free plan this requires moving the whole domain's DNS to Cloudflare; the owner confirms that move separately before it is carried out (SQ-008). Administration is over a private network, with keys only. |
| D-036 | What visitors see when the laptop is off | Decided by the owner on 2026-12-03: the site checks a health address through the tunnel and shows the demo as offline, with a recorded demo in its place. |
| D-037 | Where the site's code lives | Decided by the owner on 2026-12-03: in the existing public repository that Vercel already deploys. `site/` in this workspace holds its brief, spec and design. This is an exception to D-021. |
| D-038 | Who owns eval sets | Decided by the owner on 2026-12-03: each project keeps its own eval set in its own folder. `evals/` holds the runner and the result format. |
| D-039 | Domain name | Decided by the owner on 2026-12-03: bok1c4.com. |
| D-040 | Licence for code made public | Decided by the owner on 2026-12-03: MIT. |
| D-041 | Rules for using Railway | Decided by the owner on 2026-12-03: Railway is kept (D-002) under four rules. Every service sleeps when idle. A hard spending cap of 5 USD is set if the Hobby plan offers one (not yet checked); otherwise a usage alert. Nothing stateful or always-on runs there: no database and no telemetry stack. Each service has a stated memory budget that is measured and published. |
| D-042 | Order of model providers | Decided by the owner on 2026-12-03: Cloudflare Workers AI first, then OpenRouter's free models, with no credits bought, so that model spend stays at zero. Groq is not used for now because the owner could not sign in to it; it can be added back later. SambaNova remains allowed as a last fallback under D-027. Narrows D-027. |
| D-043 | Model for each label | Approved by the owner on 2026-12-03 as the starting point, all on Cloudflare Workers AI: simple, granite-4.0-h-micro; medium and documents with images, gemma-4-26b-a4b-it; hard, gpt-oss-120b. The fallback is OpenRouter's free models with routing to providers that train on prompts turned off. The map lives in configuration and is changed when eval results or a provider's terms call for it. Answer quality was not measured when this was approved. |

## Column guide

- **ID**: `D-NNN`, assigned in order, never reused.
- **Options stated**: only options the owner has named.
- **Outcome**: the decision in one or two sentences. A decision that is later
  replaced stays in the table, marked "Superseded by D-NNN".

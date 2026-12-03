# Open questions: platform

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

## Open

- **OQ-002** (2026-12-03) Do the stage 1 workloads fit the free tiers chosen in D-002? The limits were checked on 2026-12-03 (SQ-007 in ../shared/OPEN_QUESTIONS.md); Railway is the tight one. To be answered in the spec with measured numbers.
  Note (2026-12-03, spec draft): this cannot be answered with measured numbers in the spec, because nothing may be built or run before the spec and design are approved. SPEC.md sets the limits as requirements (R-032 to R-038) and requires measuring (R-029, R-030); the question is answered by the first measurements during the build.
- **OQ-009** (2026-12-03) What does each consuming project need from platform (deploy interface, telemetry access)? Each becomes an entry in ../shared/CONTRACTS.md.
- **OQ-011** (2026-12-03) In which languages must the shared client library that labels requests exist? `platform` owns it (approved brief, C-009). The AI layer may not be written in Go, since D-001 covers only services outside it.
- **OQ-013** (2026-12-03) What per-visitor limit and daily cap protect the public demos? Depends on the providers' real quotas (SQ-009).
- **OQ-014** (2026-12-03) Free quotas are counted per account, not per key, so development and eval runs draw from the same daily quota as the public demos. How is the quota shared between the two sets of keys, so that a test run cannot exhaust what visitors need?
- **OQ-015** (2026-12-03) Is the Railway Hobby plan's fee of 5 USD a month inside the budget of 0 to 5 USD (D-020)? D-020 says the plan "is already paid for". If the fee is inside, it uses the whole budget and every other provider must cost exactly 0; if it is outside, 5 USD is left for the rest. The domain's yearly fee is not mentioned either. SPEC.md R-032 depends on this.
- **OQ-016** (2026-12-03) Is "development" a deployed environment, or only the owner's machine and CI runs? The owner asked for two sets of keys per provider, which implies two environments, but no decision says whether both are deployed. A deployed development environment would count against the same Railway credit (about 0.5 GB of always-on memory in total, SQ-007), the same daily model allowance (OQ-014), and Supabase's limit of two active projects. SPEC.md R-006, R-035 and R-039 depend on this.
- **OQ-017** (2026-12-03) D-041 asks for a hard spending cap of 5 USD on Railway "if the Hobby plan offers one (not yet checked)". Checked on 2026-12-03 on Railway's usage-limits documentation page: usage limits exist on every plan, the smallest hard limit is 10 USD, and a separate soft limit only sends an email. A hard cap at 5 USD is therefore not possible. Options: an email alert at 5 USD only; or the alert at 5 USD plus a hard limit at 10 USD, which stops every workload but could let a month reach 10 USD of usage. Which does the owner want? SPEC.md R-031 depends on this.
- **OQ-018** (2026-12-03) The site's code lives in its own public repository (D-037), outside this workspace. G-1 covers `site` (it is a consumer of C-001) and D-033 says Vercel deploys from the workflow. Does the gate for `site` live in that other repository, and who writes it there, given a project session writes only inside its own folder? SPEC.md R-003 depends on this.
- **OQ-019** (2026-12-03) What tells one visitor from another for the per-visitor limit, and where is the limit enforced? Visitors are not identified (brief, non-goals). The brief says the gateway enforces the limit, and SQ-009 says it can limit "per key"; Cloudflare's rate-limiting page, read on 2026-12-03, describes only one limit applied uniformly to all requests of a gateway, and the gateway never sees the visitor, only the calling service. So the limit most likely has to be enforced by the consuming service or the client library, using something like the visitor's network address, which is personal data. Who enforces it, on what, and may that value be stored and for how long? SPEC.md R-022 depends on this.
- **OQ-020** (2026-12-03) May the text of prompts and answers be stored, in LLM traces (D-029) or in the gateway's own logs? Visitors can type personal data. Cloudflare's documentation says gateway logging is on by default and SQ-009 notes that it stores inputs and outputs. SPEC.md R-046 proposes the cautious default, no text stored anywhere, at the price of harder debugging; R-051 lists what a trace holds without the text. The owner decides.
- **OQ-021** (2026-12-03) May a caller set the label itself, or ask for a specific model, instead of leaving it to the rules of D-026? `evals` needs a judge from a different model family than the model judged (SQ-009), and repeatable eval runs, which a label alone cannot promise. Also: D-043 maps "medium and documents with images" to one model. Is "documents with images" a fourth label, or a property of a request beside its label? D-026 names three labels only. SPEC.md R-016 depends on this.
- **OQ-022** (2026-12-03) The Grafana Cloud free plan's limits are not in SQ-007. Read on 2026-12-03 from Grafana's pricing page: 10,000 active metric series, 50 GB of logs and 50 GB of traces a month, 14 days of retention, "No charges ever". What happens to data above a limit is not stated there. Is that enough to rely on, and should the coordinating session record it (P-004)? SPEC.md R-038 depends on this.
- **OQ-023** (2026-12-03) How does the deploy gate learn the result of an eval run? C-005 (eval run and result format) does not list `platform` as a consumer. Either the gate needs only "passed or failed" from the run, or platform becomes a consumer of C-005. Related: `evals` is a consumer of C-001 and C-009 but not of C-002, so it is not stated whether eval runs send telemetry. SPEC.md R-005 depends on this.
- **OQ-024** (2026-12-03) Does the rule that public demos do not depend on Google Gemini (D-027) also cover other models served through Google AI Studio? Two of OpenRouter's free models are Gemma 4 served that way, and AI Studio keeps prompts for 55 days (SQ-009). They are not Gemini models and are listed as not training on prompts, but they run under the same provider. SPEC.md R-044 depends on this.
- **OQ-025** (2026-12-03) Who creates and looks after the Supabase databases of D-002? The brief's deploy path names only Vercel and Railway, and no goal covers databases, so SPEC.md leaves them out. Two facts make this pressing: the free plan allows two active projects in total, which with two sets of keys means one development and one production database shared by every project; and a project is paused after one week without activity (SQ-007), which takes a quiet demo offline.
- **OQ-026** (2026-12-03) CI definitions for GitHub Actions (D-033) must live in `.github/` at the repository root, which is outside `platform/`. Root CLAUDE.md rule 1 says a project session writes only inside its own folder, and the root is owned by the coordinating session. Who writes and owns the CI definitions that implement the deploy path and its gates? This does not change the spec's wording but blocks the design.
- **OQ-027** (2026-12-03) Three facts about the gateway are not confirmed, and requirements rest on them. (a) Label routing has not been tried on a free Cloudflare account (SQ-009); if it is missing, D-025 switches to the Portkey gateway on Cloudflare Workers. (b) SQ-009 says gateway routes accept only the OpenAI chat request format; it is not checked that embedding requests (D-028) and requests with images (D-043) can pass through the gateway, which "every model call goes through one gateway" requires. (c) It is not checked whether a service can call the gateway without holding a Cloudflare token that would also let it call Workers AI directly. All three need an account, which only the owner creates. SPEC.md R-015, R-024 and R-043 depend on this.
- **OQ-028** (2026-12-03) D-043 names a Workers AI model for each label but only "OpenRouter's free models" as the fallback. Which OpenRouter model answers each label, and which one answers requests with images (only one listed free model reads images, SQ-009)? Is SambaNova, which D-042 allows as a last fallback, used at all? SPEC.md R-017 and R-019 depend on this.
- **OQ-029** (2026-12-03) D-041 says each Railway service's memory budget is "measured and published". The brief's G-6 lists load-test results, uptime and cost as what is published, not memory. SPEC.md measures memory now (R-029) and leaves publishing to the G-6 slice. Is that the owner's intent, and should G-6 name the memory figures?

## Resolved

- **OQ-001** (raised 2026-12-03, resolved 2026-12-03) What are the non-goals of this project? None were stated at initialization.
  Answer: The list in BRIEF.md, approved by the owner with the brief.
- **OQ-012** (raised 2026-12-03, resolved 2026-12-03) Is the order of delivery proposed in BRIEF.md right?
  Answer: Yes: the minimal platform (G-1 to G-4), then G-5 to G-7, then the laptop cluster. Approved by the owner with the brief.
- **OQ-003** (raised 2026-12-03, resolved 2026-12-03) Which tools implement GitOps, load testing, metrics and LLM tracing? None were named.
  Answer: Argo CD, k6, Grafana Cloud with OpenTelemetry, and LLM traces in the same pipeline (D-029 to D-033). Approved by the owner.
- **OQ-010** (raised 2026-12-03, resolved 2026-12-03) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.
  Answer: Go (D-001). Decided by the owner.
- **OQ-004** (raised 2026-12-03, resolved 2026-12-03) Does platform provide log aggregation? incident-agent is described as using logs, but logs are not in this project's stated scope.
  Answer: Yes, platform provides logs (D-011). Accepted by the owner.
- **OQ-005** (raised 2026-12-03, resolved 2026-12-03) Who owns fault injection for incident-agent: platform or incident-agent?
  Answer: Split: platform owns the mechanism, incident-agent the catalogue and labels (D-013). Accepted by the owner.
- **OQ-006** (raised 2026-12-03, resolved 2026-12-03) Where does the shared eval harness live: shared/, platform, or somewhere else?
  Answer: In its own project, evals/ (D-010). Accepted by the owner.
- **OQ-007** (raised 2026-12-03, resolved 2026-12-03) Does platform host the demo Odoo instance(s) used by odoo-copilot and doc-intake? Related to D-004.
  Answer: Yes, platform runs it from the definition odoo-copilot owns (D-015). Accepted by the owner.
- **OQ-008** (raised 2026-12-03, resolved 2026-12-03) Platform has no stated AI feature. What does 'publish its own eval results and metrics' mean for it?
  Answer: It publishes load-test results, uptime and cost (D-018). Accepted by the owner.

## Proposed changes to shared/

- **P-001** (2026-12-03) File: CONTRACTS.md
  Change: add a contract for model access: how a service calls a model through the gateway, including the label and the limits. Provider `platform`; consumers `ask-boris`, `odoo-copilot`, `doc-intake`, `incident-agent`, `evals`.
  Reason: D-025 and D-026 create an interface every AI project depends on, and no contract records it.
  Status: Applied 2026-12-03, as C-009
- **P-002** (2026-12-03) File: CONTRACTS.md
  Change: reword C-001 from "how a project describes itself so GitOps can deploy it" to "how a project describes itself so it can be deployed".
  Reason: stage 1 has no GitOps; deploys go through GitHub Actions to Vercel and Railway (D-033). GitOps arrives only in stage 2 (D-030).
  Status: Proposed
- **P-003** (2026-12-03) File: DECISIONS.md
  Change: amend D-041 to record that Railway's smallest hard limit is 10 USD, and the owner's answer to OQ-017.
  Reason: D-041 leaves the cap "not yet checked"; it is now checked and a 5 USD hard cap is not possible.
  Status: Proposed
- **P-004** (2026-12-03) File: OPEN_QUESTIONS.md (shared)
  Change: add to SQ-007 the facts read on 2026-12-03 from the providers' own pages. Railway: hard limit minimum 10 USD, soft limit by email; a Serverless service sleeps 5 to 10 minutes after its last outbound packet, and telemetry, database connections and private-network traffic all count. Grafana Cloud free plan: 10,000 active series, 50 GB logs, 50 GB traces, 14 days retention, behaviour above a limit not stated. Add to SQ-009: Cloudflare AI Gateway's rate limit is described as uniform per gateway, and its logging is on by default.
  Reason: D-029, D-041 and the brief's G-3 rest on these limits, and they are recorded nowhere.
  Status: Proposed
- **P-005** (2026-12-03) File: CONTRACTS.md
  Change: once OQ-023 is answered, either add `platform` as a consumer of C-005 or note that the deploy gate uses only a run's pass or fail; and state whether `evals` is a consumer of C-002.
  Reason: the eval gate of G-1 depends on an eval result, and no contract carries it to platform.
  Status: Proposed
- **P-006** (2026-12-03) File: CONTRACTS.md
  Change: when the schemas of C-001, C-002 and C-009 are defined, they must be able to carry what SPEC.md already requires. C-001: the hosting target, a memory budget and no always-on option for Railway (R-003, R-028, R-050). C-002: project, service and environment on every item, and the content of an LLM trace (R-012, R-051). C-009: the label, the provider and model that answered, and distinct "no capacity" and "limit reached" results (R-016, R-020 to R-023).
  Reason: the spec fixes these behaviours before any schema exists; the contracts and the consumers' specs should not contradict them.
  Status: Proposed

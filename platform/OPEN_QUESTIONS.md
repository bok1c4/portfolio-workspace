# Open questions: platform

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

## Open

- **OQ-002** (2026-12-03) Do the stage 1 workloads fit the free tiers chosen in D-002? The limits were checked on 2026-12-03 (SQ-007 in ../shared/OPEN_QUESTIONS.md); Railway is the tight one. To be answered in the spec with measured numbers.
  Note (2026-12-03, spec draft): this cannot be answered with measured numbers in the spec, because nothing may be built or run before the spec and design are approved. SPEC.md sets the limits as requirements (R-032 to R-038) and requires measuring (R-029, R-030); the question is answered by the first measurements during the build.
- **OQ-009** (2026-12-03) What does each consuming project need from platform (deploy interface, telemetry access)? Each becomes an entry in ../shared/CONTRACTS.md.
- **OQ-027** (2026-12-03) Three facts about the gateway are not confirmed, and requirements rest on them. (a) Label routing has not been tried on a free Cloudflare account (SQ-009); if it is missing, D-025 switches to the Portkey gateway on Cloudflare Workers. (b) SQ-009 says gateway routes accept only the OpenAI chat request format; it is not checked that embedding requests (D-028) and requests with images (D-043) can pass through the gateway, which "every model call goes through one gateway" requires. (c) It is not checked whether a service can call the gateway without holding a Cloudflare token that would also let it call Workers AI directly. All three need an account, which only the owner creates. (d) Added 2026-12-03: production must have gateway logging off and development may have it on (OQ-020); it is not checked whether one gateway can do both or two are needed. SPEC.md R-015, R-017, R-019, R-024, R-043, R-046 and R-055 depend on this.
  Note (2026-12-03): the owner's answer in chat: these need not be confirmed before the spec is put up for approval. If the spec is approved, checking them is the first step of the design, once the owner has created the Cloudflare account and the development keys; a failed check brings the affected requirement back to the owner.

## Resolved

- **OQ-030** (raised 2026-12-03, resolved 2026-12-03) Where are the daily counts and the monthly records kept? The per-visitor limit (R-022, R-053), each environment's share of the daily allowance (R-019, R-023, R-025, R-048) and the monthly figures (R-030, R-049) all need state that survives a service going to sleep and is shared between services, CI runs and the owner's machine. Nothing stateful may run on Railway (D-041), the client library runs inside those sleeping services (OQ-019), the gateway only counts requests uniformly, the telemetry store keeps 14 days (D-029), and the Supabase databases are a later slice (OQ-025). As things stand the limits could only be kept in memory and would reset whenever a service sleeps. Either a small store is allowed for the minimal platform, or the database slice moves forward, or the limits are accepted as approximate at first. The owner decides.
  Answer: Platform may use one small free store outside Railway, only for these counts and the monthly records. The product is chosen in the design and must cost 0. Given by the owner in chat.
- **OQ-031** (raised 2026-12-03, resolved 2026-12-03) What does the per-visitor limit of 10 calls a day count? Per demo, or across every demo on the site? And does an embedding call count: one question to `ask-boris` is an embedding call plus a generation call, which would make the limit five questions. SPEC.md R-022 depends on this.
  Answer: Only calls that generate text count; embedding calls do not. The 10 a day are shared across every demo on the site. Given by the owner in chat.
- **OQ-011** (raised 2026-12-03, resolved 2026-12-03) In which languages must the shared client library that labels requests exist? `platform` owns it (approved brief, C-009). The AI layer may not be written in Go, since D-001 covers only services outside it.
  Answer: Python first. A Go version is added only when a Go service needs to call a model. Given by the owner in chat.
- **OQ-013** (raised 2026-12-03, resolved 2026-12-03) What per-visitor limit and daily cap protect the public demos? Depends on the providers' real quotas (SQ-009).
  Answer: 10 model calls a day per visitor. The daily cap for production is 60 percent of the daily allowance: 6,000 of the 10,000 Workers AI units. Given by the owner in chat.
- **OQ-014** (raised 2026-12-03, resolved 2026-12-03) Free quotas are counted per account, not per key, so development and eval runs draw from the same daily quota as the public demos. How is the quota shared between the two sets of keys, so that a test run cannot exhaust what visitors need?
  Answer: 60 percent of the daily allowance for visitors, 40 percent for development. Eval runs, including the ones that gate a deploy, count as development. Given by the owner in chat.
- **OQ-015** (raised 2026-12-03, resolved 2026-12-03) Is the Railway Hobby plan's fee of 5 USD a month inside the budget of 0 to 5 USD (D-020)? D-020 says the plan "is already paid for". If the fee is inside, it uses the whole budget and every other provider must cost exactly 0; if it is outside, 5 USD is left for the rest. The domain's yearly fee is not mentioned either. SPEC.md R-032 depends on this.
  Answer: Inside. The Railway fee is the whole budget; every other provider must cost exactly 0, and Railway usage stays within its included credit. The domain's yearly fee is not counted. Given by the owner in chat.
- **OQ-016** (raised 2026-12-03, resolved 2026-12-03) Is "development" a deployed environment, or only the owner's machine and CI runs? The owner asked for two sets of keys per provider, which implies two environments, but no decision says whether both are deployed. A deployed development environment would count against the same Railway credit (about 0.5 GB of always-on memory in total, SQ-007), the same daily model allowance (OQ-014), and Supabase's limit of two active projects. SPEC.md R-006, R-035 and R-039 depend on this.
  Answer: Development is the owner's machine and CI runs only. Only production is deployed. Given by the owner in chat.
- **OQ-017** (raised 2026-12-03, resolved 2026-12-03) D-041 asks for a hard spending cap of 5 USD on Railway "if the Hobby plan offers one (not yet checked)". Checked on 2026-12-03 on Railway's usage-limits documentation page: usage limits exist on every plan, the smallest hard limit is 10 USD, and a separate soft limit only sends an email. A hard cap at 5 USD is therefore not possible. Options: an email alert at 5 USD only; or the alert at 5 USD plus a hard limit at 10 USD, which stops every workload but could let a month reach 10 USD of usage. Which does the owner want? SPEC.md R-031 depends on this.
  Answer: An email alert at 5 USD and a hard limit at 10 USD. Given by the owner in chat.
- **OQ-018** (raised 2026-12-03, resolved 2026-12-03) The site's code lives in its own public repository (D-037), outside this workspace. G-1 covers `site` (it is a consumer of C-001) and D-033 says Vercel deploys from the workflow. Does the gate for `site` live in that other repository, and who writes it there, given a project session writes only inside its own folder? SPEC.md R-003 depends on this.
  Answer: The gate lives in the site's repository and is written by the site's own session, following platform's requirements. Platform writes nothing there. Given by the owner in chat.
- **OQ-019** (raised 2026-12-03, resolved 2026-12-03) What tells one visitor from another for the per-visitor limit, and where is the limit enforced? Visitors are not identified (brief, non-goals). The brief says the gateway enforces the limit, and SQ-009 says it can limit "per key"; Cloudflare's rate-limiting page, read on 2026-12-03, describes only one limit applied uniformly to all requests of a gateway, and the gateway never sees the visitor, only the calling service. So the limit most likely has to be enforced by the consuming service or the client library, using something like the visitor's network address, which is personal data. Who enforces it, on what, and may that value be stored and for how long? SPEC.md R-022 depends on this.
  Answer: The client library enforces the limit for every project, using a salted hash of the network address, kept for one day and never stored in telemetry. Given by the owner in chat.
- **OQ-020** (raised 2026-12-03, resolved 2026-12-03) May the text of prompts and answers be stored, in LLM traces (D-029) or in the gateway's own logs? Visitors can type personal data. Cloudflare's documentation says gateway logging is on by default and SQ-009 notes that it stores inputs and outputs. SPEC.md R-046 proposes the cautious default, no text stored anywhere, at the price of harder debugging; R-051 lists what a trace holds without the text. The owner decides.
  Answer: Never in production: no prompt or answer text is stored anywhere and gateway logging is off there. Development and eval runs, which use only synthetic data, may store text. Given by the owner in chat.
- **OQ-021** (raised 2026-12-03, resolved 2026-12-03) May a caller set the label itself, or ask for a specific model, instead of leaving it to the rules of D-026? `evals` needs a judge from a different model family than the model judged (SQ-009), and repeatable eval runs, which a label alone cannot promise. Also: D-043 maps "medium and documents with images" to one model. Is "documents with images" a fourth label, or a property of a request beside its label? D-026 names three labels only. SPEC.md R-016 depends on this.
  Answer: Only calls made with development keys may name a model, from an allowed list, so evals can pick a judge and repeat runs; production always goes by label. An image is a property of a request, not a fourth label: such a request always goes to a model that reads images. Given by the owner in chat.
- **OQ-022** (raised 2026-12-03, resolved 2026-12-03) The Grafana Cloud free plan's limits are not in SQ-007. Read on 2026-12-03 from Grafana's pricing page: 10,000 active metric series, 50 GB of logs and 50 GB of traces a month, 14 days of retention, "No charges ever". What happens to data above a limit is not stated there. Is that enough to rely on, and should the coordinating session record it (P-004)? SPEC.md R-038 depends on this.
  Answer: Yes, it is enough to build on, with our own ceiling at half of each limit, reported in the monthly record. Given by the owner in chat.
- **OQ-023** (raised 2026-12-03, resolved 2026-12-03) How does the deploy gate learn the result of an eval run? C-005 (eval run and result format) does not list `platform` as a consumer. Either the gate needs only "passed or failed" from the run, or platform becomes a consumer of C-005. Related: `evals` is a consumer of C-001 and C-009 but not of C-002, so it is not stated whether eval runs send telemetry. SPEC.md R-005 depends on this.
  Answer: The gate reads only whether the eval run passed or failed. Platform does not become a consumer of C-005. Eval runs send telemetry, so `evals` is to be added to C-002 (P-005). Given by the owner in chat.
- **OQ-024** (raised 2026-12-03, resolved 2026-12-03) Does the rule that public demos do not depend on Google Gemini (D-027) also cover other models served through Google AI Studio? Two of OpenRouter's free models are Gemma 4 served that way, and AI Studio keeps prompts for 55 days (SQ-009). They are not Gemini models and are listed as not training on prompts, but they run under the same provider. SPEC.md R-044 depends on this.
  Answer: Yes. Nothing served through Google AI Studio is used in production. Given by the owner in chat.
- **OQ-025** (raised 2026-12-03, resolved 2026-12-03) Who creates and looks after the Supabase databases of D-002? The brief's deploy path names only Vercel and Railway, and no goal covers databases, so SPEC.md leaves them out. Two facts make this pressing: the free plan allows two active projects in total, which with two sets of keys means one development and one production database shared by every project; and a project is paused after one week without activity (SQ-007), which takes a quiet demo offline.
  Answer: Platform owns the two Supabase projects, one development and one production, shared by all projects, and keeping them from pausing. It is a later slice with a new goal in the brief, not part of the minimal spec. Given by the owner in chat.
- **OQ-026** (raised 2026-12-03, resolved 2026-12-03) CI definitions for GitHub Actions (D-033) must live in `.github/` at the repository root, which is outside `platform/`. Root CLAUDE.md rule 1 says a project session writes only inside its own folder, and the root is owned by the coordinating session. Who writes and owns the CI definitions that implement the deploy path and its gates? This does not change the spec's wording but blocks the design.
  Answer: `.github/` belongs to platform, as the one exception to the rule that a project session writes only in its own folder (P-007). Given by the owner in chat.
- **OQ-028** (raised 2026-12-03, resolved 2026-12-03) D-043 names a Workers AI model for each label but only "OpenRouter's free models" as the fallback. Which OpenRouter model answers each label, and which one answers requests with images (only one listed free model reads images, SQ-009)? Is SambaNova, which D-042 allows as a last fallback, used at all? SPEC.md R-017 and R-019 depend on this.
  Answer: `particle-ai/particle-1` for every label as the starting point, in configuration, to be changed when eval results exist. SambaNova is not used. Given by the owner in chat.
- **OQ-029** (raised 2026-12-03, resolved 2026-12-03) D-041 says each Railway service's memory budget is "measured and published". The brief's G-6 lists load-test results, uptime and cost as what is published, not memory. SPEC.md measures memory now (R-029) and leaves publishing to the G-6 slice. Is that the owner's intent, and should G-6 name the memory figures?
  Answer: Measure in the minimal platform; publishing is added to G-6 and specified with that slice. Given by the owner in chat.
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
  Status: Proposed; the answer is now given (OQ-017) and is included in P-008
- **P-004** (2026-12-03) File: OPEN_QUESTIONS.md (shared)
  Change: add to SQ-007 the facts read on 2026-12-03 from the providers' own pages. Railway: hard limit minimum 10 USD, soft limit by email; a Serverless service sleeps 5 to 10 minutes after its last outbound packet, and telemetry, database connections and private-network traffic all count. Grafana Cloud free plan: 10,000 active series, 50 GB logs, 50 GB traces, 14 days retention, behaviour above a limit not stated. Add to SQ-009: Cloudflare AI Gateway's rate limit is described as uniform per gateway, and its logging is on by default.
  Reason: D-029, D-041 and the brief's G-3 rest on these limits, and they are recorded nowhere.
  Status: Proposed
- **P-005** (2026-12-03) File: CONTRACTS.md
  Change: add `evals` as a consumer of C-002, since eval runs send telemetry; leave C-005 without `platform`, noting that the deploy gate uses only a run's pass or fail (owner, OQ-023).
  Reason: the eval gate of G-1 depends on an eval result, and no contract carries it to platform.
  Status: Proposed
- **P-006** (2026-12-03) File: CONTRACTS.md
  Change: when the schemas of C-001, C-002 and C-009 are defined, they must be able to carry what SPEC.md already requires. C-001: the hosting target, a memory budget and no always-on option for Railway (R-003, R-028, R-050). C-002: project, service and environment on every item, and the content of an LLM trace (R-012, R-051). C-009: the label, an image mark, a named model for development calls, the environment, what identifies the visitor, the provider and model that answered, and distinct "no capacity" and "limit reached" results (R-016, R-020 to R-023, R-053 to R-055).
  Reason: the spec fixes these behaviours before any schema exists; the contracts and the consumers' specs should not contradict them.
  Status: Proposed
- **P-007** (2026-12-03) File: root CLAUDE.md (and CONVENTIONS.md, branch rule)
  Change: state that `.github/` at the repository root belongs to `platform`, and that the platform session may write there, as the one exception to rule 1 and to "a work branch changes files in one project folder only".
  Reason: GitHub Actions reads CI definitions only from `.github/` at the root, and platform owns the deploy path (D-033). Decided by the owner on 2026-12-03 (OQ-026).
  Status: Proposed
- **P-008** (2026-12-03) File: DECISIONS.md
  Change: record the owner's decisions of 2026-12-03 given as answers to platform's open questions, since they bind other projects: the Railway fee is the whole budget and every other provider costs 0 (OQ-015, refines D-020); development is never deployed (OQ-016); alert at 5 USD and hard limit at 10 USD on Railway (OQ-017, amends D-041; replaces P-003); 10 calls a day per visitor, enforced in the client library on a salted hash of the network address kept one day (OQ-013, OQ-019); 60 percent of each daily allowance for production and 40 for development, eval runs counting as development (OQ-014); no production prompt or answer text stored, gateway logging off in production (OQ-020); only development keys may name a model, from an allowed list (OQ-021); an image is a property of a request, not a label (OQ-021, clarifies D-043); nothing served through Google AI Studio in production (OQ-024, widens D-027); fallback model `particle-ai/particle-1`, SambaNova not used (OQ-028, narrows D-042); the client library is Python first (OQ-011); platform owns the Supabase projects as a later slice (OQ-025).
  Reason: these change what `evals`, `site` and every AI project may assume, and exist so far only in platform's files.
  Status: Proposed
- **P-009** (2026-12-03) File: OPEN_QUESTIONS.md (shared) and `site/`
  Change: tell the `site` project that its deploy gate is written in its own repository by its own session and must block a deploy on a failed or missing test or eval run, as SPEC.md R-004 and R-005 say (OQ-018); and that the site needs no notice about recorded questions, because production stores no prompt text (OQ-020).
  Reason: platform cannot write in `site/` or in the site's repository.
  Status: Proposed
- **P-010** (2026-12-03) File: DECISIONS.md
  Change: record two more owner decisions of 2026-12-03: platform may use one small free store outside Railway for daily counts and monthly records, product chosen in platform's design, cost 0 (OQ-030); the per-visitor limit counts only calls that generate text and is shared across every demo (OQ-031). The first adds a provider to the ones named in D-002.
  Reason: they bind every project that calls a model, and D-002 does not name such a store.
  Status: Proposed

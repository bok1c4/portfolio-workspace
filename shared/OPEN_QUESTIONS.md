# Open questions: cross-project

Unknowns that span more than one project. Only the coordinating session edits
this file. A project session raises a cross-project question in its own
`OPEN_QUESTIONS.md`, and the coordinating session moves it here.

Decisions the owner has named but not made are in `DECISIONS.md` under
Undecided, not here.

## Open

- **SQ-007** (2026-12-03) What are the current free-tier limits of Railway, Vercel, Supabase and GitHub Actions, and do the stage 1 workloads fit? The limits were recalled from memory when D-002 was decided and must be checked against each provider's pricing page before the platform spec is approved.
  Partly answered (2026-12-03, read from each provider's own pricing and docs pages):
  - Vercel Hobby: 100 GB data transfer, 1,000,000 function invocations and 4 active CPU-hours a month; 300 s per function call; 100 deployments a day; personal or non-commercial use only. Over a limit, the feature stops until the period resets; nothing is billed.
  - Railway Hobby: 5 USD a month including 5 USD of usage, no rollover. Memory costs 10 USD per GB-month and CPU 20 USD per vCPU-month. Usage above the credit is billed. Services sleep only if Serverless is turned on for them.
  - Supabase Free: 500 MB database and 0.5 GB memory per project, 2 active projects, 5 GB egress, 1 GB file storage, 60 direct connections. A project is paused after one week without activity.
  - GitHub Actions, free personal plan, private repository: 12 USD of compute a month, about 2,000 minutes on a 2-core Linux runner (8 GB memory); 500 MB artifact storage; 6 hours per job.

  Not confirmed on an official page: that pgvector is available on Supabase
  Free, and that Railway services stay on by default.

  Still open: whether the stage 1 workloads fit. Railway is the tight one: the
  5 USD credit pays for about 0.5 GB of always-on memory in total, so several
  always-on services would go over budget (D-020). Supabase's one-week pause
  would take a quiet demo offline. Both are for the `platform` spec to answer.

  Approved by the owner on 2026-12-03 (D-041): keep Railway (no change to
  D-002) under four rules for the `platform` spec. Every Railway service
  sleeps when idle. A hard spending cap of 5 USD is set, if Railway offers one
  on the Hobby plan (not yet checked). Nothing stateful or always-on runs
  there: no database and no telemetry stack. Each service has a stated memory
  budget that is measured and published. Because Railway judges idleness by
  outbound traffic, telemetry is sent per request, never on a timer.

  Added on 2026-12-03 from `platform`'s spec and design work, read from the providers' own pages:
  - Railway: the smallest hard spending limit is 10 USD; a soft limit sends an email (D-046). A sleeping service wakes on any outbound packet, and telemetry, database connections and private-network traffic all count. "Wait for CI" waits for every check on the commit and skips the deploy on a failure; a skipped check does not block. Its configuration file is deprecated and works until 2027-01-01.
  - Grafana Cloud free plan: 10,000 active series, 50 GB of logs and 50 GB of traces a month, 14 days kept; what happens above a limit is not stated. It recommends a collector for production and offers write-only tokens.
  - GitHub free plan, private repository: no deployment environments and no secret scanning (see D-057).
  - Cloudflare: the D1 free plan allows 5 million rows read and 100,000 written a day; Workers KV allows 1,000 writes a day.
- **SQ-008** (2026-12-03) Stage 2 of D-002 runs on the owner's old laptop. What are its memory, disk and operating system, and do k3s and Odoo fit? How is it reached from the internet without opening the home network, and what do visitors see when it is off? What triggers the move to stage 2?
  Partly answered (2026-12-03, stated by the owner in chat; trimmed on 2026-12-03 to what the designs need, at the owner's instruction, platform OQ-043):
  - Memory: about 14.5 GB usable.
  - Disk: one 512 GB solid-state disk, 415 GB free.
  - Graphics: no separate graphics card.
  - It is a single node.

  Answered by the owner on 2026-12-03: the move to stage 2 happens when
  `odoo-copilot` starts (D-024).
  Approved by the owner on 2026-12-03 (D-034 to D-036), researched from the tools' own pages:
  - Operating system: Ubuntu Server 26.04 LTS, with automatic security updates.
  - Running as a server: set up to keep running unattended, with a fixed address on its own network, because a changed address is reported to break a single-node cluster.
  - Reached from the internet: Cloudflare Tunnel, run inside the cluster. It only makes outbound connections, so no port is opened at home. On the free plan it requires the whole domain's DNS to move to Cloudflare, with the site's records pointing on to Vercel.
  - When it is off: the site checks a health address through the tunnel and shows the demo as offline with a recorded demo in its place.
  - Administration: over a private network, with keys only.

  Still open after the approval: the owner's confirmation of the DNS move to
  Cloudflare before it is carried out; and the measured fit (SQ-014).
- **SQ-009** (2026-12-03) With a budget of 0 to 5 USD (D-020), which model providers have usable free tiers, and what per-visitor rate limit and daily cap protect the public demos? Feeds D-003.
  Partly answered by the owner on 2026-12-03: only free models, behind a gateway that routes by prompt complexity (D-003). Which providers, which gateway, and the limits are being researched.
  Approved by the owner on 2026-12-03 (D-025 to D-028), researched from the providers' own pages:
  - Free tiers that exist today: Google Gemini, Groq, OpenRouter free models (50 requests a day), Cloudflare Workers AI (10,000 units a day), SambaNova (20 requests a day per model), Cohere trial (evaluation only). Mistral, Cerebras, Hugging Face and GitHub Models no longer have a free tier.
  - Gemini's free tier trains on the content sent, and its terms require paid service for apps offered to users in the EEA, the UK or Switzerland. Proposed: public demos do not depend on Gemini.
  - Gateway: Cloudflare AI Gateway, hosted, so it uses no Railway memory. It can fall back between providers and limit usage per key. It cannot read the prompt, so a small rule-based check in a shared client library labels each request simple, medium or hard, and the gateway maps the label to a model. Whether this routing is on the free plan is unverified; the fallback is the open-source Portkey gateway on Cloudflare Workers.
  - Embeddings: one model only, Workers AI bge-m3, because changing it means rebuilding the index.
  - Judge for evals: a model from a different family than the one being judged.
  - Capacity without Gemini: roughly 100 to 250 chat turns a day in total (estimate). Groq's free limits could not be read without logging in and must be read from the console by the owner before the model map is fixed.
  - Limits for public demos: a per-visitor rate limit and a daily cap at the gateway, values to be set in the `platform` spec once the real quotas are known.

  Checked on 2026-12-03 in a browser, on Groq's and Cloudflare's own pages:
  - Groq free plan, per model and counted for the whole account: gpt-oss-120b, gpt-oss-20b and qwen3.8-27b each allow 30 requests a minute, 1,000 requests a day, 8,000 tokens a minute and 200,000 tokens a day. The token limits bind first: 8,000 tokens a minute is two or three questions a minute when each carries retrieved passages, and 200,000 a day is roughly 60 to 100 such questions per model.
  - Cloudflare AI Gateway: its pricing page says the core features are free on all plans, and the routing page names no plan restriction. Routes can branch on a label the app sends, enforce request limits per key and fall back when a limit is reached. They need the provider keys stored in the gateway and accept only the OpenAI chat request format. Not yet confirmed by creating a route on a free account.

  Decided by the owner on 2026-12-03 (D-042): Workers AI first, then OpenRouter's free models, no credits bought; Groq is not used for now.

  Checked on 2026-12-03 in a browser, on Cloudflare's and OpenRouter's own pages, replacing the estimate above:
  - Workers AI free plan: 10,000 units a day for the whole account, reset at 00:00 UTC. Past that, requests fail; nothing is billed. Text generation allows 300 requests a minute. Cloudflare states it keeps no inputs or outputs after a request and does not train on them; turning on logging or caching in the gateway does store them.
  - Some Workers AI models need a paid plan and are excluded: kimi-k2.6, kimi-k2.7-code, glm-5.2, glm-5.3, glm-5.3-flash, the deepseek-v4 models and inkling-2-small.
  - Cost per question, assuming 3,000 tokens in and 400 out (an assumption, to be measured): granite-4.0-h-micro about 9 units (about 1,150 questions a day if used alone), gemma-4-26b-a4b-it about 38 (about 260), gpt-oss-20b about 65 (about 150), gpt-oss-120b about 123 (about 80), llama-3.3-70b about 162 (about 60). All five list function calling; gemma-4-26b also lists vision. qwen3-30b-a3b-fp8 is cheap but marked deprecated.
  - Embeddings are negligible against the allowance: bge-m3 costs 1,075 units per million tokens.
  - OpenRouter free models: 20 requests a minute and 50 a day until 10 credits have been bought, then 1,000 a day. More keys or accounts do not raise this. Eleven free models are listed today. Those served by Nvidia (four) and Liquid (one) may train on prompts. The ones that do not: recursive/flint-v1.1, scaledown/toolcall, baidu/ernie-5.5-flash-preview, particle-ai/particle-1 (also reads images), and two Gemma 4 models served through Google AI Studio, which keeps prompts for 55 days.
  - Correction (2026-12-04, found by platform's live checks, platform OQ-058): the line above is wrong about particle-ai/particle-1. Without the `:free` suffix it is a billed variant, and its free variant is served only by an endpoint that trains on prompts, which the account forbids. The other models named there as not training were read from OpenRouter's pages, not tried; only recursive/flint-v1.1:free has been confirmed by a live call (D-052).

  Approved by the owner on 2026-12-03 as the starting point (D-043): simple,
  granite-4.0-h-micro; medium and documents with images,
  gemma-4-26b-a4b-it; hard, gpt-oss-120b; OpenRouter as the fallback with
  routing to providers that train turned off. Answer quality is not yet
  measured for any of them.

  Checked on 2026-12-03 on a free Cloudflare account, created that day by the owner's instruction: a gateway named `portfolio-dev` was created, and a route named `by-label` was built and deployed on it at no cost. The route sends requests labelled hard to gpt-oss-120b, with a fallback, and everything else to granite-4.0-h-micro, all on Workers AI. So routing by label is available on the free plan. Three further findings: the route editor in the dashboard is visual only, and a route can also be set through Cloudflare's API, which is how it would be kept in the repository; the gateway lists OpenRouter and Groq among its providers; the gateway stores prompts and responses by default, which is a setting to decide for production. A live request through the route has not been made yet, because it needs an API token.

  Still open: a live request through the route; checking the model map
  against eval results; the per-visitor limit and daily cap; how eval runs
  share the daily allowance with visitors; whether the production gateway
  stores prompts and responses.

  Added on 2026-12-03 from `platform`'s design work: gateway routes branch on metadata sent in a header and can limit requests per metadata value; the gateway's Run permission covers every gateway in the account. The owner's later decisions on limits, storage of text, the fallback model and Google AI Studio are D-047 to D-052.

- **SQ-011** (2026-12-03) What is the target date, and which two or three projects form a presentable portfolio on their own if work stops early?
  Partly answered by the owner on 2026-12-03: `site`, `ask-boris` and `evals` form the presentable set (D-023). The target date is still open.
- **SQ-014** (2026-12-03) How much memory and disk do the stage 2 workloads need together (k3s, GitOps, the Odoo demo with its databases, telemetry, fault injection), and do they fit the laptop's 14.5 GB of usable memory with a stated headroom? Is the single disk acceptable for telemetry, which writes continuously? If a local model is used (D-003), it would run on CPU only, since there is no separate graphics card: is that acceptable, and how much memory may it take?
  Partly answered (2026-12-03, estimate from published figures, not measured): about 6 to 7 GB in total. Operating system and tunnel 1.0, k3s 1.6, Argo CD 1.0, Odoo with two workers 1.0, PostgreSQL 1.0, Chaos Mesh 0.85, Alloy 0.3. That leaves about 7.5 GB free. Telemetry is acceptable on the single disk if kept to 7 to 15 days locally. Still open: measuring it. No local model is planned (D-027).
- **SQ-016** (2026-12-03) Where do the `odoo-copilot` and `doc-intake` backends run: on Railway, where they add to the memory budget of D-041, or on the laptop, where they are offline whenever it is? D-002 says only that backend services "may move onto the cluster" in stage 2.
- **SQ-017** (2026-12-03) For the `site` project, raised by `platform` (P-009): the site's deploy gate is written in the site's own repository by its own session, and must block a deploy on a failed or missing test or eval run, as `platform/SPEC.md` R-004 and R-005 say. The site needs no notice about recorded questions, because production stores no prompt text (D-049). Open until the site's spec takes it in.
  Note (2026-12-04): `site/BRIEF.md` takes this in as goal G-9. It stays open until the site's spec has the requirement (site OQ-018).
  Note (2026-12-06): `site/SPEC.md`, approved that day, has the requirement as R-024 and R-025. Taken in. Who turns off automatic deploys and stores the deploy key is left for the build (site OQ-018).
  Note (2026-12-06), the site's design, approved that day (site P-013): the gate is a workflow in the site's repository. Its jobs that run code hold no key; a last job, which runs none of the repository's code, needs the tests and holds the deploy key (site ADR-0004).
- **SQ-018** (2026-12-03) For the `evals` project, raised by `platform` (P-013): the command a deploy gate runs must end with a failing status whenever the run did not finish, including when the client library refuses a call with "limit reached" or "no capacity". Eval runs use development keys and draw on the development share of the daily allowance (D-048), which is 4,000 Workers AI units a day. Open until the evals spec takes it in.
  Note (2026-12-04): `evals/BRIEF.md` takes this in as goal G-2. It stays open until the `evals` spec has the requirement.
  Note (2026-12-04): `evals/SPEC.md`, approved that day, has the requirement as R-022 and R-024. Taken in; nothing further is open here.

## Resolved

- **SQ-001** (raised 2026-12-03, resolved 2026-12-03) In what order are the projects built?
  Answer: A minimal `platform`, then `ask-boris` together with `evals`, then `odoo-copilot`, `doc-intake`, `incident-agent` (D-022). Given by the owner.
- **SQ-002** (raised 2026-12-03, resolved 2026-12-03) How many projects may be in the build phase at once?
  Answer: Two (D-022). Given by the owner.
  Note (2026-12-05): `platform` is not counted in the two (D-022 as amended).
- **SQ-003** (raised 2026-12-03, resolved 2026-12-03) Does a portfolio site already exist that `site/` should start from, or is it built new?
  Answer: A site exists at bok1c4.com and `site/` starts from it. Given by the owner. The coordinating session identified its repository as `bok1c4/prtf` (public, Next.js 15, React 19, Tailwind 4, served by Vercel); the owner has not yet confirmed that this is the repository meant. How its code comes into this workspace is open (SQ-015).
  Note (2026-12-04): the owner confirmed `bok1c4/prtf` in the `site` session (site OQ-009; D-037).
- **SQ-004** (raised 2026-12-03, resolved 2026-12-03) Who owns each eval set: the project being evaluated, or `evals/`?
  Answer: Each project keeps its own eval set; `evals/` holds the runner and the result format (D-038). Approved by the owner.
- **SQ-005** (raised 2026-12-03, resolved 2026-12-03) Which tools implement GitOps, metrics, logs, tracing and CI? None have been named.
  Answer: Grafana Cloud with OpenTelemetry, Argo CD with Sealed Secrets, Chaos Mesh, k6, UptimeRobot and GitHub Actions (D-029 to D-033). Researched by the coordinating session and approved by the owner.
- **SQ-006** (raised 2026-12-03, resolved 2026-12-03) Where do the repositories live remotely, and are they public from the first commit?
  Answer: One private GitHub repository for the workspace (D-021); the site's code stays in its existing public repository (D-037). A project becomes public when it is split out. Approved by the owner.
- **SQ-010** (raised 2026-12-03, resolved 2026-12-03) Which licence applies to code that is made public?
  Answer: MIT (D-040). Approved by the owner.
- **SQ-012** (raised 2026-12-03, resolved 2026-12-03) What domain name does the site use?
  Answer: bok1c4.com (D-039). Approved by the owner.
- **SQ-013** (raised 2026-12-03, resolved 2026-12-03) Three proposals awaited confirmation: who owns eval sets, the backend language, and the model providers.
  Answer: All three confirmed by the owner: eval sets belong to each project (D-038), the backend language is Go (D-001), and models are free hosted ones behind a gateway, with no local model planned (D-003, D-025 to D-027).
- **SQ-015** (raised 2026-12-03, resolved 2026-12-03) The existing site lives in its own public repository (SQ-003), while D-021 puts every project in a folder of this private one. Does `site/` hold the site's code, or only its brief, spec and design, with the code staying in the existing repository?
  Answer: The code stays in the existing public repository; `site/` holds its brief, spec and design (D-037). Approved by the owner.
- **SQ-019** (raised 2026-12-04, resolved 2026-12-06) For `evals`, `site` and `platform`, raised by `evals`: how does a result get from a CI run in this repository to the site in its own repository, at a cost of 0? The owner's direction is that results are files in this repository, apart from `main`'s code, read by the site when it builds (D-060). Open: how a run on `main` writes such a file when the gate workflow's token is read-only today, where exactly the files live, and how the site's build learns of a new one (evals OQ-025, site OQ-005).
  Note (2026-12-04), the site's side: reading the files needs no key, because this repository is public. What remains for the site is how a rebuild is started when a new result exists, and what a build does with a missing or malformed file (site OQ-017).
  Note (2026-12-05), the answer `evals` proposes in its approved design (evals P-012, ADR-0002): results live at the root of a branch `eval-results`, written by a second job of the gate workflow that holds no model key and runs only the harness's `publish` command from `main`. That job needs permission to write repository contents, which cannot be given for one branch, so the branch gets a rule against forced pushes and deletion; that a published result is never changed rests on that job being the only writer. The list of results is rebuilt from the files on every publish. This is one side's proposal: the question stays open until `platform` has designed the workflow side and the owner has allowed the write permission, which goes against the workflow's present rule that its token is read-only. Also open: what starts the site's build after a new result (evals OQ-047, site OQ-017).
  Note (2026-12-06), the site's side, from its approved spec (site P-011): the site agrees to the branch `eval-results`. A timer in the site's own repository starts its build at least every 6 hours, so nothing in this repository has to notify the site and no key crosses between the two (site SPEC.md R-020, R-021). A missing or malformed file is shown as "could not be read" and does not stop the build (R-038 to R-040). What remains open is `platform`'s: the publish job and its permission to write the branch.
  Note (2026-12-06), the site's design (site P-013): the build fetches `main` and the results branch by Git at fixed commits, reads only the result files it needs, and treats a missing branch as "no results", so the site builds today without one (site ADR-0002). A timer in the site's repository asks the live site what it was built from and builds only when the workspace has moved (site ADR-0003).
  Answer: as `evals` proposed and the site agreed. Results live at the root of a branch `eval-results`, written only by the gate workflow's publish job, which runs the harness's `publish` command from `main` and holds no model key. That job alone gets permission to write repository contents; every other job keeps the read-only token. The branch gets a rule against forced pushes and deletion, so a published result is never changed or removed, and `main` stays protected by pull requests and the gate. The site reads the branch by Git when it builds, on its own timer. The owner allowed the write permission in the coordinating session on 2026-12-06 ("Yes, allow it"), with these safeguards (D-073). Left to build: the branch, its rule, its read-only checkout for eval jobs and the publish job, by `platform`.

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
- **SQ-008** (2026-12-03) Stage 2 of D-002 runs on the owner's old laptop. What are its CPU, memory, disk and operating system, and do k3s and Odoo fit? How is it reached from the internet without opening the home network, and what do visitors see when it is off? What triggers the move to stage 2?
  Partly answered (2026-12-03, hardware stated by the owner in chat):
  - Memory: about 14.5 GB usable.
  - Disk: one 512 GB solid-state disk, 415 GB free.
  - Graphics: no separate graphics card.

  Still open: the operating system it will run as a server; whether k3s and Odoo fit (not yet
  measured, see SQ-014); how it is reached from the internet without opening
  the home network; what visitors see when it is off. The owner asked on
  2026-12-03 for these to be answered by research and brought back as a
  proposal.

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

  Still open after the approval: Groq's free limits, to be read from its
  console by the owner; whether routing by label is on the gateway's free
  plan; which model serves each label; the per-visitor limit and daily cap.
- **SQ-011** (2026-12-03) What is the target date, and which two or three projects form a presentable portfolio on their own if work stops early?
  Partly answered by the owner on 2026-12-03: `site`, `ask-boris` and `evals` form the presentable set (D-023). The target date is still open.
- **SQ-014** (2026-12-03) How much memory and disk do the stage 2 workloads need together (k3s, GitOps, the Odoo demo with its databases, telemetry, fault injection), and do they fit the laptop's 14.5 GB of usable memory with a stated headroom? Is the single disk acceptable for telemetry, which writes continuously? If a local model is used (D-003), it would run on CPU only, since there is no separate graphics card: is that acceptable, and how much memory may it take?
  Partly answered (2026-12-03, estimate from published figures, not measured): about 6 to 7 GB in total. Operating system and tunnel 1.0, k3s 1.6, Argo CD 1.0, Odoo with two workers 1.0, PostgreSQL 1.0, Chaos Mesh 0.85, Alloy 0.3. That leaves about 7.5 GB free. Telemetry is acceptable on the single disk if kept to 7 to 15 days locally. Still open: measuring it. No local model is planned (D-027).
- **SQ-016** (2026-12-03) Where do the `odoo-copilot` and `doc-intake` backends run: on Railway, where they add to the memory budget of D-041, or on the laptop, where they are offline whenever it is? D-002 says only that backend services "may move onto the cluster" in stage 2.

## Resolved

- **SQ-001** (raised 2026-12-03, resolved 2026-12-03) In what order are the projects built?
  Answer: A minimal `platform`, then `ask-boris` together with `evals`, then `odoo-copilot`, `doc-intake`, `incident-agent` (D-022). Given by the owner.
- **SQ-002** (raised 2026-12-03, resolved 2026-12-03) How many projects may be in the build phase at once?
  Answer: Two (D-022). Given by the owner.
- **SQ-003** (raised 2026-12-03, resolved 2026-12-03) Does a portfolio site already exist that `site/` should start from, or is it built new?
  Answer: A site exists at bok1c4.com and `site/` starts from it. Given by the owner. The coordinating session identified its repository as `bok1c4/prtf` (public, Next.js 15, React 19, Tailwind 4, served by Vercel); the owner has not yet confirmed that this is the repository meant. How its code comes into this workspace is open (SQ-015).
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

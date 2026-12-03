# Open questions: cross-project

Unknowns that span more than one project. Only the coordinating session edits
this file. A project session raises a cross-project question in its own
`OPEN_QUESTIONS.md`, and the coordinating session moves it here.

Decisions the owner has named but not made are in `DECISIONS.md` under
Undecided (D-001 to D-003), not here.

## Open

- **SQ-001** (2026-12-03) In what order are the projects built? Proposed and not yet confirmed: a minimal `platform`, then `ask-boris` together with `evals`, then `odoo-copilot`, `doc-intake`, `incident-agent`.
- **SQ-002** (2026-12-03) How many projects may be in the build phase at once? Proposed and not yet confirmed: two.
- **SQ-003** (2026-12-03) Does a portfolio site already exist that `site/` should start from, or is it built new?
- **SQ-004** (2026-12-03) Who owns each eval set: the project being evaluated, or `evals/`?
- **SQ-005** (2026-12-03) Which tools implement GitOps, metrics, logs, tracing and CI? None have been named.
- **SQ-006** (2026-12-03) Where do the repositories live remotely, and are they public from the first commit?
- **SQ-007** (2026-12-03) What are the current free-tier limits of Railway, Vercel, Supabase and GitHub Actions, and do the stage 1 workloads fit? The limits were recalled from memory when D-002 was decided and must be checked against each provider's pricing page before the platform spec is approved.
- **SQ-008** (2026-12-03) Stage 2 of D-002 runs on the owner's old laptop. What are its CPU, memory, disk and operating system, and do k3s and Odoo fit? How is it reached from the internet without opening the home network, and what do visitors see when it is off? What triggers the move to stage 2?
- **SQ-009** (2026-12-03) With a budget of 0 to 5 USD (D-020), which model providers have usable free tiers, and what per-visitor rate limit and daily cap protect the public demos? Feeds D-003.
- **SQ-010** (2026-12-03) Which licence applies to code that is made public? Proposed and not yet confirmed: MIT.
- **SQ-011** (2026-12-03) What is the target date, and which two or three projects form a presentable portfolio on their own if work stops early?
- **SQ-012** (2026-12-03) What domain name does the site use?
- **SQ-013** (2026-12-03) Who owns eval sets was proposed as: each project owns its own, `evals` owns the runner and result format (see SQ-004). Backend language was proposed as Go (D-001). Model providers were proposed as free-tier hosted APIs behind one interface, with a local model on the laptop if it has the memory (D-003, SQ-009). None of these three is confirmed.

## Resolved

None yet.

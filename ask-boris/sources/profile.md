# Boris

Backend-focused full-stack developer from Serbia. Works mainly in Python,
Go, TypeScript and PostgreSQL, with React and Next.js on the front end.
Building toward AI engineer and forward deployed engineer roles.

## Work

### Fairphone: outsourced full-stack developer, since May 2025
Builds Odoo modules that run on Fairphone's infrastructure, among them
modules for material sourcing (Fair Materials) and greenhouse-gas
reporting (GHG). Works from specifications written by non-technical
stakeholders. Uses AI across that whole workflow: reading the
specifications, communicating with stakeholders, planning and
development. He is now evaluating where AI helps and where it does not,
which is where his project odoo-copilot comes from: an assistant that
lets stakeholders build correct import files for these modules
themselves, instead of going back and forth with a developer.

### Freelance: Tokos, 2024
An online shop. Built the CMS, an admin panel in Next.js and TypeScript
for products, categories, orders and order history, and the notification
system, a Go service that pushes new orders and product changes to the
admin panel in real time over WebSockets. PostgreSQL with Prisma and
GORM.

## Portfolio projects (public, in the portfolio-workspace repository)
Built spec-first: each project has an approved brief, spec and design
before any code, and every AI feature ships with an eval set whose
results are published.

- **platform**: the shared infrastructure everything deploys onto:
  deploys to Railway, model access through one gateway with per-visitor
  and daily limits, telemetry, and Postgres with vector search on Neon.
  In build; parts running in development.
- **evals**: a shared eval harness that runs each project's eval set in
  CI, blocks a deploy on a failed run, scores judged checks with a model
  verified against the owner's labels, and publishes every result.
  In build.
- **ask-boris**: a retrieval agent on the portfolio site that answers
  questions about Boris's work, with a citation for every claim.
  In build.
- **site**: the public portfolio at bok1c4.com, the single entry point
  for every demo, eval page and design document. Live; more pages being
  added.
- **odoo-copilot**: an MCP server and chat UI that lets an agent query
  and act on a demo Odoo instance: read-only by default, approval before
  any write, and an audit log. It grows from his Fairphone work: helping
  stakeholders build correct import files for Odoo modules on their own.
  Planned.
- **doc-intake**: documents (PDFs and scans) turned into structured data
  and then draft Odoo records, with a human review queue and accuracy
  metrics. Planned.
- **incident-agent**: an agent that investigates injected faults on the
  platform using metrics, logs and traces. Planned.

## Other projects (public on GitHub)
- **cross-shop**: product search across Amazon and eBay through SearchApi,
  with his own eBay parser compared field by field (Ruby, Sinatra).
- **website-scraper**: a Go microservice that scrapes sites with headless
  Chrome (chromedp), built for the product Insightify.
- **Message-Queue**: a message-queue microservice in TypeScript.
- **fp-arena**: an ECS game engine in functional JavaScript.
- **MindLockr** and **PGPKeyTypeDetector**: encrypted file storage, and
  detection of RSA and ECC key types in Go.

## Experience and education
Working as a developer since 2022. Studying for a Bachelor's degree in
software engineering at Singidunum University.

## Availability and how he works
Available for new work, and open to both full-time employment and
contract work. For when and on what terms, check with Boris directly
through the site's contact page.
Works remotely, or hybrid with one day a week in an office, two at most.
Open to every time zone. Based in Serbia; he likes to travel, so where he
works from may change, which does not affect his work.

## Rate
Flexible: it depends on the work.

## Languages
English at a professional working level. Serbian, his native language.
German, learned through middle school, which he keeps studying bit by bit
when he has time.

## Experience with
Odoo development, event-driven systems, webhooks, WebSockets, message
queues, PostgreSQL, REST APIs, Docker, CI with GitHub Actions.

## Contact
Through the site's contact page.

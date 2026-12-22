# Local GitHub knowledge · implementation handoff

21 December 2026 · proposal for coordination and owner review

Start with a read-only bot on the machine that needs the data. Its first useful result is a local search hit with a reproducible source link, even with the network disabled. Keep the existing production build, API, pins and evals intact.

**Newer than this page:** the studio site now collects and searches the three pilot READMEs, and the portfolio no longer has Ask Boris. Read [the plan after the studio assistant](10-plan-after-the-studio-assistant.md) before starting anything below.

**First assignment, if the shared collector goes ahead** — Read [the audit](01-current-architecture.md), [the bot brief](04-github-bot.md) and [the task order](07-implementation-tasks.md). Start with G0. Use cross-shop, scout and website-scraper as the pilot. Demonstrate changed content, unchanged content at a new commit and a completely unchanged source. Stop the pilot at local search and report the evidence in [the verification matrix](08-verification-plan.md).

## Reading order

1. [Current systems and measured differences](01-current-architecture.md) · [raw evidence](audit.json)
2. [Proposed architecture and tradeoffs](02-proposed-architecture.md)
3. [Candidate data contract](03-data-contract.md)
4. [Bot brief and synchronization behavior](04-github-bot.md)
5. [Ask Boris and model evaluation](05-ask-boris-migration.md)
6. [Blog consumption](06-blog-integration.md)
7. [Implementation sequence and ownership](07-implementation-tasks.md)
8. [Verification and rollback](08-verification-plan.md)
9. [Private storage migration brief](09-private-storage-migration-brief.md)
10. [Plan after the studio assistant](10-plan-after-the-studio-assistant.md)

These are planning notes. No active contract, project approval, release, scheduled job or permission to send data to a model follows from them. The workspace rules in ../../CLAUDE.md require owner approval at each project gate. Keep this folder out of the new knowledge corpus. Before committing Markdown here, address the existing broad workspace glob in the next reviewed pin update, or move the notes outside that glob.

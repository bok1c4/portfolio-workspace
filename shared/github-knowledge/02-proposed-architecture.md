# Proposed local architecture

GitHub → read-only local collector → validated immutable snapshot → local search, portfolio preview and blog reader. Ask Boris can consume the same snapshot through an adapter. Production remains on the existing release path.

Use a Python project under github-knowledge/ in portfolio-workspace so fixtures and policies can be compared with Ask Boris. Keep runtime data under XDG_DATA_HOME/portfolio-knowledge, defaulting to ~/.local/share/portfolio-knowledge. Give only the local user access. Keep it outside Git, static public directories and CI artifacts. A timer on that host can refresh it. A hosted Actions runner cannot directly refresh this directory.

| Choice | Reason | Revisit when |
|---|---|---|
| JSON manifest and immutable UTF-8 blobs | Readable from Python and Next.js, easy to inspect offline | Large scans become measurable |
| Derived SQLite FTS5 index per snapshot | Zero inference calls and rebuildable from local text | A labeled search benchmark shows missed paraphrases |
| One pointer updated atomically | Consumers can pin one consistent generation | Independent consumers need different freshness guarantees |
| Manual promotion to public pins | Existing citations, releases and evals remain reproducible | Owner changes C-015 and release policy |

The local collector may track HEAD for allowed files automatically. The published portfolio and production Ask Boris continue to use reviewed pins. If a public update is wanted later, produce a proposed diff outside the checkout, verify ancestry, run the existing version/eval process and review before merging. Never write a generated snapshot back into a repository the bot follows.

Open decisions for the owner include local schedule, retention, blog location and whether inference may ever leave the machine. Defaults for the pilot are manual refresh, retain both pilot generations, file-based blog preview and no outbound inference.

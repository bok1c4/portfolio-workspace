-- The reachability Worker's database (design-stage-2.md, "Addition:
-- reachability from a Cloudflare Worker"; R-075). Created by the
-- `cloudflare-reachability` job of gate; the Worker never creates a table.

-- One row per check: when it ran, whether the health address was
-- reachable, what the last try saw, and how many tries it took (1 or 2).
CREATE TABLE IF NOT EXISTS checks (
  checked_at TEXT NOT NULL,          -- ISO 8601, UTC
  reachable INTEGER NOT NULL,        -- 1 or 0
  detail TEXT NOT NULL,              -- "200", "status 530", "timeout", "bad answer"
  tries INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS checks_at ON checks (checked_at);

-- One row: what the owner was last told, so a mail is sent only when the
-- state changes, and since when it holds.
CREATE TABLE IF NOT EXISTS state (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  told TEXT NOT NULL,                -- "up" or "down"
  since TEXT NOT NULL
);

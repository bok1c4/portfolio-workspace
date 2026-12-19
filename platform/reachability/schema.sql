-- The reachability Worker's database (design-stage-2.md, "Addition:
-- reachability from a Cloudflare Worker"; R-075). Created by the
-- `cloudflare-reachability` job of gate; the Worker never creates a table.

-- One row per check: when it ran, whether the health address was
-- reachable, what it saw, and the tries (always 1).
CREATE TABLE IF NOT EXISTS checks (
  checked_at TEXT NOT NULL,          -- ISO 8601, UTC
  reachable INTEGER NOT NULL,        -- 1 or 0
  detail TEXT NOT NULL,              -- "200", "status 530", "timeout", "bad answer"
  tries INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS checks_at ON checks (checked_at);

-- One row: what the owner was last told ("up" or "down") and since when,
-- and how many checks in a row have failed, from when, so the owner is
-- mailed at the second failure in a row and once more when it answers.
CREATE TABLE IF NOT EXISTS state (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  told TEXT NOT NULL,                -- "up" or "down"
  since TEXT NOT NULL,
  fails INTEGER NOT NULL,            -- failed checks in a row
  first_fail TEXT                    -- when the current run of failures began
);

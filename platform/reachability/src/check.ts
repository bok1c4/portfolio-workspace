// The reachability check (design-stage-2.md, "Addition: reachability from a
// Cloudflare Worker"; R-075). Everything the outside world provides comes in
// through Deps, so the tests can run it without a network or a mail server.

export interface Deps {
  db: D1Database;
  healthUrl: string;
  alerts: boolean; // mail only while true
  fetch: (url: string, init: RequestInit) => Promise<Response>;
  sleep: (ms: number) => Promise<void>;
  now: () => Date;
  send: (subject: string, body: string) => Promise<void>;
}

export const RETRY_AFTER_MS = 120_000; // the second try, 2 minutes later
export const TIMEOUT_MS = 5_000;

export interface Try {
  ok: boolean;
  detail: string;
}

// One request to the health address. Reachable means C-013's JSON:
// version 1 and `demos` an object.
export async function askOnce(deps: Deps): Promise<Try> {
  let res: Response;
  try {
    res = await deps.fetch(deps.healthUrl, { signal: AbortSignal.timeout(TIMEOUT_MS), redirect: "manual" });
  } catch (e) {
    return { ok: false, detail: e instanceof Error && e.name === "TimeoutError" ? "timeout" : "no answer" };
  }
  if (res.status !== 200) return { ok: false, detail: `status ${res.status}` };
  try {
    const body = (await res.json()) as { version?: unknown; demos?: unknown };
    const demos = body.demos;
    if (body.version === 1 && typeof demos === "object" && demos !== null && !Array.isArray(demos)) {
      return { ok: true, detail: "200" };
    }
  } catch {
    // not JSON
  }
  return { ok: false, detail: "bad answer" };
}

export interface Result {
  reachable: boolean;
  detail: string;
  tries: number;
  mailed: "down" | "up" | null;
}

// One check: a try, and a second one 2 minutes later if the first failed.
// Records it, and mails the owner when the state changes.
export async function runCheck(deps: Deps): Promise<Result> {
  let t = await askOnce(deps);
  let tries = 1;
  if (!t.ok) {
    await deps.sleep(RETRY_AFTER_MS);
    t = await askOnce(deps);
    tries = 2;
  }
  const at = deps.now().toISOString();
  await deps.db
    .prepare("INSERT INTO checks (checked_at, reachable, detail, tries) VALUES (?, ?, ?, ?)")
    .bind(at, t.ok ? 1 : 0, t.detail, tries)
    .run();

  const state = await deps.db.prepare("SELECT told, since FROM state WHERE id = 1").first<{ told: string; since: string }>();
  const told = state?.told ?? "up";
  const now = t.ok ? "up" : "down";
  let mailed: Result["mailed"] = null;
  if (now !== told) {
    if (deps.alerts) {
      if (now === "down") {
        await deps.send(
          "health.bok1c4.com is not reachable",
          `The health address did not answer twice, 2 minutes apart (${t.detail}), at ${at}.\n` +
            "You will get one more mail when it answers again.\n",
        );
      } else {
        const since = state?.since ?? at;
        const minutes = Math.round((Date.parse(at) - Date.parse(since)) / 60_000);
        await deps.send(
          "health.bok1c4.com is reachable again",
          `The health address answers again at ${at}, after about ${minutes} minutes (since ${since}).\n`,
        );
      }
      mailed = now;
    }
    await deps.db
      .prepare("INSERT INTO state (id, told, since) VALUES (1, ?, ?) ON CONFLICT(id) DO UPDATE SET told = excluded.told, since = excluded.since")
      .bind(now, at)
      .run();
  }
  return { reachable: t.ok, detail: t.detail, tries, mailed };
}

// A month's counts, for the monthly record (R-030): how many checks, and
// how many found the address reachable. `month` is "YYYY-MM".
export async function monthCounts(db: D1Database, month: string): Promise<{ month: string; checks: number; reachable: number } | null> {
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(month)) return null;
  const row = await db
    .prepare("SELECT COUNT(*) AS checks, COALESCE(SUM(reachable), 0) AS reachable FROM checks WHERE substr(checked_at, 1, 7) = ?")
    .bind(month)
    .first<{ checks: number; reachable: number }>();
  return { month, checks: row?.checks ?? 0, reachable: row?.reachable ?? 0 };
}

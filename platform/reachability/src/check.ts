// The reachability check (design-stage-2.md, "Addition: reachability from a
// Cloudflare Worker"; R-075). Everything the outside world provides comes in
// through Deps, so the tests can run it without a network or a mail server.

export interface Deps {
  db: D1Database;
  healthUrl: string;
  alerts: boolean; // mail only while true
  fetch: (url: string, init: RequestInit) => Promise<Response>;
  now: () => Date;
  send: (subject: string, body: string) => Promise<void>;
}

export const TIMEOUT_MS = 5_000;
// R-075: "two checks in a row" find it unreachable. One check per run, so
// at a 15-minute schedule the owner is told at most about 30 minutes after
// an outage begins, within the hour. No run waits.
export const FAILS_TO_TELL = 2;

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
  fails: number;
  mailed: "down" | "up" | null;
}

interface State {
  told: string;
  since: string;
  fails: number;
  first_fail: string | null;
}

// One check: one try, recorded; the owner is mailed when the second check
// in a row fails, and once when it answers again.
export async function runCheck(deps: Deps): Promise<Result> {
  const t = await askOnce(deps);
  const at = deps.now().toISOString();
  await deps.db
    .prepare("INSERT INTO checks (checked_at, reachable, detail, tries) VALUES (?, ?, ?, 1)")
    .bind(at, t.ok ? 1 : 0, t.detail)
    .run();

  const st: State = (await deps.db.prepare("SELECT told, since, fails, first_fail FROM state WHERE id = 1").first<State>()) ?? {
    told: "up",
    since: at,
    fails: 0,
    first_fail: null,
  };
  let mailed: Result["mailed"] = null;
  const next: State = { ...st };
  if (t.ok) {
    next.fails = 0;
    next.first_fail = null;
    if (st.told === "down") {
      if (deps.alerts) {
        const minutes = Math.round((Date.parse(at) - Date.parse(st.since)) / 60_000);
        await deps.send(
          "health.bok1c4.com is reachable again",
          `The health address answers again at ${at}, about ${minutes} minutes after it was first found unreachable (${st.since}).\n`,
        );
        mailed = "up";
      }
      next.told = "up";
      next.since = at;
    }
  } else {
    next.fails = st.fails + 1;
    next.first_fail = st.first_fail ?? at;
    if (next.fails >= FAILS_TO_TELL && st.told === "up") {
      if (deps.alerts) {
        await deps.send(
          "health.bok1c4.com is not reachable",
          `The health address did not answer at ${next.fails} checks in a row, the first at ${next.first_fail} and the last at ${at} (${t.detail}).\n` +
            "You will get one more mail when it answers again.\n",
        );
        mailed = "down";
      }
      next.told = "down";
      next.since = next.first_fail;
    }
  }
  await deps.db
    .prepare(
      "INSERT INTO state (id, told, since, fails, first_fail) VALUES (1, ?, ?, ?, ?) " +
        "ON CONFLICT(id) DO UPDATE SET told = excluded.told, since = excluded.since, fails = excluded.fails, first_fail = excluded.first_fail",
    )
    .bind(next.told, next.since, next.fails, next.first_fail)
    .run();
  return { reachable: t.ok, detail: t.detail, fails: next.fails, mailed };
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

// Tests of the reachability check (R-075, R-026, R-082; design-stage-2.md,
// "Addition: reachability from a Cloudflare Worker", task T-56).
import { env } from "cloudflare:test";
import { beforeEach, describe, expect, it } from "vitest";
import { type Deps, monthCounts, runCheck } from "../src/check";
import { type Env, handleFetch } from "../src/index";
import schemaText from "../schema.sql?raw";

const HEALTH = "https://health.bok1c4.com/";
const GOOD = JSON.stringify({ version: 1, checked_at: "x", demos: { probe: "ready" } });

async function freshDb(): Promise<void> {
  await env.DB.exec("DROP TABLE IF EXISTS checks; DROP TABLE IF EXISTS state;");
  for (const stmt of schemaText.replace(/--[^\n]*/g, "").split(";").map((s) => s.trim()).filter(Boolean)) {
    await env.DB.prepare(stmt).run();
  }
}

// A fake world: each request takes the next answer; "fail" throws.
function world(answers: Array<number | "fail" | "notjson">, opts: { alerts?: boolean; start?: string } = {}) {
  const asked: string[] = [];
  const mails: Array<{ subject: string; body: string }> = [];
  let clock = Date.parse(opts.start ?? "2026-12-11T10:00:00Z");
  const deps: Deps = {
    db: env.DB,
    healthUrl: HEALTH,
    alerts: opts.alerts ?? true,
    fetch: async (url) => {
      asked.push(url);
      const a = answers.shift();
      if (a === undefined || a === "fail") throw new Error("no route");
      if (a === "notjson") return new Response("<html>", { status: 200 });
      return new Response(a === 200 ? GOOD : "error code: 1033", { status: a });
    },
    now: () => new Date(clock),
    send: async (subject, body) => {
      mails.push({ subject, body });
    },
  };
  return { deps, asked, mails, advance: (min: number) => (clock += min * 60_000) };
}

async function rows(): Promise<Array<{ reachable: number; detail: string; tries: number }>> {
  return (await env.DB.prepare("SELECT reachable, detail, tries FROM checks ORDER BY rowid").all<{ reachable: number; detail: string; tries: number }>()).results;
}

describe("R-075: one check is one try, recorded", () => {
  beforeEach(freshDb);

  it("TestR075ReachableCheckIsRecorded", async () => {
    const w = world([200]);
    const r = await runCheck(w.deps);
    expect(r).toMatchObject({ reachable: true, fails: 0, mailed: null });
    expect(w.asked.length).toBe(1);
    expect(await rows()).toEqual([{ reachable: 1, detail: "200", tries: 1 }]);
  });

  it("TestR075UnreachableCheckIsRecorded", async () => {
    const w = world(["fail"]);
    const r = await runCheck(w.deps);
    expect(r).toMatchObject({ reachable: false, fails: 1, detail: "no answer" });
    expect(await rows()).toEqual([{ reachable: 0, detail: "no answer", tries: 1 }]);
  });

  it("TestR075AnAnswerThatIsNotC013sJsonIsUnreachable", async () => {
    const w = world(["notjson", 530]);
    expect((await runCheck(w.deps)).detail).toBe("bad answer");
    expect((await runCheck(w.deps)).detail).toBe("status 530");
  });
});

describe("R-075: told at the second failure in a row, and once when it answers again", () => {
  beforeEach(freshDb);

  it("TestR075OneFailureAloneSendsNoMail", async () => {
    const w = world([530, 200, 530, 200]);
    for (let i = 0; i < 4; i++) {
      expect((await runCheck(w.deps)).mailed).toBeNull();
      w.advance(15);
    }
    expect(w.mails).toEqual([]);
  });

  it("TestR075OneMailDownOneMailUpNoneWhileTheStateHolds", async () => {
    const w = world([530, 530, 530, 530, 200, 200]);
    const got: Array<string | null> = [];
    for (let i = 0; i < 6; i++) {
      got.push((await runCheck(w.deps)).mailed);
      w.advance(15);
    }
    expect(got).toEqual([null, "down", null, null, "up", null]);
    expect(w.mails.map((m) => m.subject)).toEqual([
      "health.bok1c4.com is not reachable",
      "health.bok1c4.com is reachable again",
    ]);
    expect(w.mails[0].body).toMatch(/2 checks in a row/);
    expect(w.mails[1].body).toMatch(/about 60 minutes after/);
  });

  it("TestR075NoMailWhileAlertsAreOff", async () => {
    const w = world([530, 530, 200], { alerts: false });
    for (let i = 0; i < 3; i++) expect((await runCheck(w.deps)).mailed).toBeNull();
    expect(w.mails).toEqual([]);
  });
});

describe("R-026, R-082: it asks only the health address, and says nothing of the server", () => {
  beforeEach(freshDb);

  it("TestR026OnlyTheHealthAddressIsRequested", async () => {
    const w = world([530, 530, 200]);
    for (let i = 0; i < 3; i++) await runCheck(w.deps);
    expect(new Set(w.asked)).toEqual(new Set([HEALTH]));
  });

  it("TestR082MailsNameOnlyTheAddressTheTimeAndTheState", async () => {
    const w = world([530, 530, 200]);
    for (let i = 0; i < 3; i++) {
      await runCheck(w.deps);
      w.advance(15);
    }
    expect(w.mails.length).toBe(2);
    for (const m of w.mails) {
      expect(m.subject + m.body).not.toMatch(/\b\d{1,3}(\.\d{1,3}){3}\b/); // no IPv4 address
    }
  });
});

describe("R-075, R-030: a month's counts", () => {
  beforeEach(freshDb);

  it("TestR075MonthCountsChecksAndReachableOnes", async () => {
    const w = world([200, 530, 200], { start: "2026-12-31T23:30:00Z" });
    await runCheck(w.deps); // 2026-12, reachable
    w.advance(15);
    await runCheck(w.deps); // 2026-12-31T23:45, unreachable
    w.advance(60);
    await runCheck(w.deps); // 2027-01, reachable
    expect(await monthCounts(env.DB, "2026-12")).toEqual({ month: "2026-12", checks: 2, reachable: 1 });
    expect(await monthCounts(env.DB, "2027-01")).toEqual({ month: "2027-01", checks: 1, reachable: 1 });
    expect(await monthCounts(env.DB, "2026-13")).toBeNull();
  });

  it("TestR075MonthAddressAnswersJsonAndRefusesABadMonth", async () => {
    const e = env as unknown as Env;
    const ok = await handleFetch(new Request("https://reachability.example/month?m=2026-12"), e);
    expect(ok.status).toBe(200);
    expect(ok.headers.get("Cache-Control")).toBe("public, max-age=300");
    expect(await ok.json()).toEqual({ month: "2026-12", checks: 0, reachable: 0 });
    expect((await handleFetch(new Request("https://reachability.example/month?m=12-2026"), e)).status).toBe(400);
    expect((await handleFetch(new Request("https://reachability.example/other"), e)).status).toBe(404);
  });
});

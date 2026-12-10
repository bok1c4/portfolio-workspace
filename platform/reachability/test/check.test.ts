// Tests of the reachability check (R-075, R-026, R-082; design-stage-2.md,
// "Addition: reachability from a Cloudflare Worker", task T-56).
import { env } from "cloudflare:test";
import { beforeEach, describe, expect, it } from "vitest";
import { type Deps, RETRY_AFTER_MS, monthCounts, runCheck } from "../src/check";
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
  const slept: number[] = [];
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
    sleep: async (ms) => {
      slept.push(ms);
      clock += ms;
    },
    now: () => new Date(clock),
    send: async (subject, body) => {
      mails.push({ subject, body });
    },
  };
  return { deps, asked, slept, mails, advance: (min: number) => (clock += min * 60_000) };
}

async function rows(): Promise<Array<{ reachable: number; detail: string; tries: number }>> {
  return (await env.DB.prepare("SELECT reachable, detail, tries FROM checks ORDER BY rowid").all<{ reachable: number; detail: string; tries: number }>()).results;
}

describe("R-075: one check is a try and, if it fails, one more 2 minutes later", () => {
  beforeEach(freshDb);

  it("TestR075ReachableOnTheFirstTry", async () => {
    const w = world([200]);
    const r = await runCheck(w.deps);
    expect(r).toMatchObject({ reachable: true, tries: 1, mailed: null });
    expect(w.slept).toEqual([]);
    expect(await rows()).toEqual([{ reachable: 1, detail: "200", tries: 1 }]);
  });

  it("TestR075AFailedThenGoodSecondTryCountsAsReachable", async () => {
    const w = world([530, 200]);
    const r = await runCheck(w.deps);
    expect(r).toMatchObject({ reachable: true, tries: 2, mailed: null });
    expect(w.slept).toEqual([RETRY_AFTER_MS]);
  });

  it("TestR075TwoFailedTriesCountAsUnreachable", async () => {
    const w = world([530, "fail"]);
    const r = await runCheck(w.deps);
    expect(r).toMatchObject({ reachable: false, tries: 2, detail: "no answer" });
    expect(await rows()).toEqual([{ reachable: 0, detail: "no answer", tries: 2 }]);
  });

  it("TestR075AnAnswerThatIsNotC013sJsonIsUnreachable", async () => {
    const w = world(["notjson", "notjson"]);
    expect((await runCheck(w.deps)).detail).toBe("bad answer");
  });
});

describe("R-075: the owner is told once when it goes down and once when it comes back", () => {
  beforeEach(freshDb);

  it("TestR075OneMailDownOneMailUpNoneWhileTheStateHolds", async () => {
    const w = world([530, 530, 530, 530, 530, 530, 200, 200]);
    expect((await runCheck(w.deps)).mailed).toBe("down");
    w.advance(15);
    expect((await runCheck(w.deps)).mailed).toBeNull();
    w.advance(15);
    expect((await runCheck(w.deps)).mailed).toBeNull();
    w.advance(15);
    expect((await runCheck(w.deps)).mailed).toBe("up");
    w.advance(15);
    expect((await runCheck(w.deps)).mailed).toBeNull();
    expect(w.mails.map((m) => m.subject)).toEqual([
      "health.bok1c4.com is not reachable",
      "health.bok1c4.com is reachable again",
    ]);
    expect(w.mails[1].body).toMatch(/after about \d+ minutes/);
  });

  it("TestR075NoMailWhileAlertsAreOff", async () => {
    const w = world([530, 530, 200], { alerts: false });
    expect((await runCheck(w.deps)).mailed).toBeNull();
    expect((await runCheck(w.deps)).mailed).toBeNull();
    expect(w.mails).toEqual([]);
  });
});

describe("R-026, R-082: it asks only the health address, and says nothing of the server", () => {
  beforeEach(freshDb);

  it("TestR026OnlyTheHealthAddressIsRequested", async () => {
    const w = world([530, 530, 200]);
    await runCheck(w.deps);
    await runCheck(w.deps);
    expect(new Set(w.asked)).toEqual(new Set([HEALTH]));
  });

  it("TestR082MailsNameOnlyTheAddressTheTimeAndTheState", async () => {
    const w = world([530, 530, 200]);
    await runCheck(w.deps);
    w.advance(30);
    await runCheck(w.deps);
    for (const m of w.mails) {
      expect(m.subject + m.body).not.toMatch(/\b\d{1,3}(\.\d{1,3}){3}\b/); // no IPv4 address
    }
  });
});

describe("R-075, R-030: a month's counts", () => {
  beforeEach(freshDb);

  it("TestR075MonthCountsChecksAndReachableOnes", async () => {
    const w = world([200, 530, 530, 200], { start: "2026-12-31T23:30:00Z" });
    await runCheck(w.deps); // 2026-12, reachable
    await runCheck(w.deps); // 2026-12-31T23:32, unreachable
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
    expect(await ok.json()).toEqual({ month: "2026-12", checks: 0, reachable: 0 });
    expect((await handleFetch(new Request("https://reachability.example/month?m=12-2026"), e)).status).toBe(400);
    expect((await handleFetch(new Request("https://reachability.example/other"), e)).status).toBe(404);
  });
});

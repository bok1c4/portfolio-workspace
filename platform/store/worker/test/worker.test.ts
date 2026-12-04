// The count store Worker's own tests, in Cloudflare's local runtime with a
// local D1 (design, "The count store Worker", "Testing without Cloudflare").
// Each title starts with the requirement it proves. The shared examples are
// in examples.test.ts.
import { env, SELF } from "cloudflare:test";
import { beforeEach, describe, expect, it } from "vitest";
import { forgetMemory, NOT_A_VISITOR } from "../src/calls";
import { SCHEMA_VERSION } from "../src/index";
import {
  applySchema,
  ask,
  BASE_LIMITS,
  call,
  DEV,
  dump,
  freshStores,
  PROD,
  SCHEMA_SQL,
  setLimits,
  simple,
  TABLES,
  todayUtc,
} from "./helpers";

const VISITOR = "203.0.113.7"; // documentation range (RFC 5737), not a real visitor
const VISITOR_V6 = "2001:db8:85a3:8d3::"; // documentation range (RFC 3849), cut to 64 bits

const DAY1 = new Date("2026-03-10T23:59:00Z");
const DAY2 = new Date("2026-03-11T00:01:00Z");

beforeEach(freshStores);

describe("the runtime", () => {
  it("R-056: the tests run inside workerd, Cloudflare's runtime, not Node", () => {
    expect(navigator.userAgent).toBe("Cloudflare-Workers");
  });
});

describe("schema and health", () => {
  it("R-056: schema.sql applies twice without error and creates only the tables of the design", async () => {
    await applySchema(env.DB);
    await applySchema(env.DB);
    const tables = await env.DB.prepare(
      "select name from sqlite_master where type = 'table' and name not like 'sqlite_%' and name not like '_cf_%' order by name",
    ).all<{ name: string }>();
    expect(tables.results.map((r) => r.name)).toEqual([...TABLES].sort());
  });

  it("R-056: health returns the schema version that schema.sql declares", async () => {
    const declared = /^-- schema_version: (\d+)$/m.exec(SCHEMA_SQL);
    expect(declared).not.toBeNull();
    expect(Number(declared![1])).toBe(SCHEMA_VERSION);
    const answer = await call(DEV, "health");
    expect(answer).toEqual({ status: 200, body: { env: "dev", schema: SCHEMA_VERSION } });
  });

  it("R-025: the Worker built from wrangler.toml's dev environment answers as dev", async () => {
    const response = await SELF.fetch("https://counts.example.test/v1/health", {
      headers: { Authorization: `Bearer ${env.COUNT_STORE_SECRET}` },
    });
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ env: "dev", schema: SCHEMA_VERSION });
  });
});

describe("authentication", () => {
  for (const auth of ["none", "wrong", "Bearer", "Basic ZmFrZTpmYWtl", `Bearer ${"x".repeat(500)}`]) {
    it(`R-025: a call with authorization "${auth.slice(0, 20)}" is refused with 401 and the database is untouched`, async () => {
      await setLimits(PROD);
      const before = await dump(env.DB_PROD);
      for (const name of ["reserve", "settle", "purge", "limits", "usage", "figures", "month", "record", "health"]) {
        const answer = await call(PROD, name, {
          auth,
          body: simple({ visitor: VISITOR }),
          query: { day: todayUtc() },
        });
        expect(answer.status, name).toBe(401);
        expect(answer.body, name).toEqual({ env: "prod", error: "unauthorized" });
      }
      // Not even the day's salt was made: nothing ran before the check.
      expect(await dump(env.DB_PROD)).toEqual(before);
    });
  }

  it("R-025: the production Worker refuses the development secret", async () => {
    await setLimits(PROD);
    const answer = await call(PROD, "reserve", {
      auth: `Bearer ${DEV.COUNT_STORE_SECRET}`,
      body: simple({ visitor: VISITOR }),
    });
    expect(answer.status).toBe(401);
    expect((await dump(env.DB_PROD)).reservations).toEqual([]);
  });

  it("R-025: a Worker with no secret set refuses every call", async () => {
    const answer = await call({ ...DEV, COUNT_STORE_SECRET: undefined }, "health", {
      auth: "Bearer undefined",
    });
    expect(answer.status).toBe(401);
  });
});

describe("answers", () => {
  it("R-025: every answer names its environment, errors included", async () => {
    await setLimits(DEV);
    const answers = [
      await call(DEV, "nothing"),
      await call(DEV, "reserve", { method: "GET" }),
      await call(DEV, "reserve", { rawBody: "not json" }),
      await call(DEV, "reserve", { body: { id: "x" } }),
      await call(DEV, "record", { body: {} }),
      await call(DEV, "reserve", { body: simple() }),
    ];
    expect(answers.map((a) => a.status)).toEqual([404, 405, 400, 400, 404, 200]);
    for (const a of answers) expect(a.body.env).toBe("dev");
    expect(answers[2].body.field).toBe("body");
    expect(answers[3].body.field).toBe("id");
  });

  it("R-030: figures, month and record answer 404 in development and work in production", async () => {
    for (const name of ["figures", "month", "record"]) {
      expect((await call(DEV, name, { query: { month: "2026-01" }, body: {} })).status, name).toBe(404);
    }
    expect((await call(PROD, "month", { query: { month: "2026-01" } })).status).toBe(200);
  });

  it("R-056: with no limits in the store, reserve answers 500 (the library fails closed) and writes nothing", async () => {
    const answer = await call(DEV, "reserve", { body: simple() });
    expect(answer.status).toBe(500);
    expect(answer.body).toMatchObject({ env: "dev", error: "store_error" });
    const after = await dump(env.DB);
    expect(after.reservations).toEqual([]);
    expect(after.usage).toEqual([]);
  });
});

describe("reserve", () => {
  it("R-019: a primary reservation carries the quota codes held in the store's limits", async () => {
    await setLimits(DEV, { quota_codes: ["a-code", 4006] });
    const answer = await call(DEV, "reserve", { body: simple() });
    expect(answer.body).toMatchObject({ tier: "primary", fallback_allowed: true, quota_codes: ["a-code", 4006] });
  });

  it("R-019: an image request is reserved at the rate of the image model, whatever the label", async () => {
    await setLimits(DEV, {
      "rate_in.workers-ai/@cf/example/vision": 40000,
      "rate_out.workers-ai/@cf/example/vision": 40000,
    });
    const answer = await call(DEV, "reserve", { body: simple({ image: true }) });
    expect(answer.body.units_reserved).toBe(80);
  });

  // S-9 (proposed 2026-12-04, awaiting the owner's approval): the fallback
  // model does not read images, so a request with an image has no fallback.
  for (const label of ["simple", "medium", "hard"]) {
    it(`R-055, R-019: an image request labelled ${label} reserves only against the Workers AI share: tier primary, no fallback allowed, no OpenRouter request held`, async () => {
      await setLimits(DEV);
      const answer = await call(DEV, "reserve", { body: simple({ label, image: true }) });
      expect(answer.body).toMatchObject({ tier: "primary", fallback_allowed: false, refused: null });
      const stored = await dump(env.DB);
      expect(stored.reservations).toHaveLength(1);
      expect(stored.reservations[0]).toMatchObject({ or_requests: 0 });
      const openrouter = stored.usage.find((u) => u.provider === "openrouter");
      expect(openrouter?.reserved ?? 0).toBe(0);
    });

    it(`R-055, R-019: an image request labelled ${label} with the Workers AI share spent is refused: daily, never tier fallback, and nothing is written`, async () => {
      await setLimits(DEV, { "share.workers-ai": 0 });
      const before = await dump(env.DB);
      const answer = await call(DEV, "reserve", { body: simple({ label, image: true }) });
      expect(answer.status).toBe(200);
      expect(answer.body).toMatchObject({ tier: null, fallback_allowed: false, units_reserved: 0, refused: "daily" });
      const after = await dump(env.DB);
      expect(after.reservations).toEqual(before.reservations);
      expect(after.usage).toEqual(before.usage);
    });
  }

  it("R-055, R-019: an image request whose units do not fit the Workers AI share left is refused: daily, though the OpenRouter share is free", async () => {
    // 20 units for 1,000 in and 1,000 out at the image model's rate; 19 left.
    await setLimits(DEV, { "share.workers-ai": 19 });
    const answer = await call(DEV, "reserve", { body: simple({ image: true }) });
    expect(answer.body).toMatchObject({ tier: null, refused: "daily" });
    const text = await call(DEV, "reserve", { body: simple() });
    expect(text.body).toMatchObject({ tier: "primary", fallback_allowed: true });
  });

  it("R-055, R-019: in production an image request with the share spent is refused: daily and counts no question for the visitor", async () => {
    await setLimits(PROD, { "share.workers-ai": 0 });
    const answer = await call(PROD, "reserve", { body: ask(VISITOR, crypto.randomUUID(), { image: true }) });
    expect(answer.body).toMatchObject({ tier: null, fallback_allowed: false, refused: "daily" });
    const stored = await dump(env.DB_PROD);
    expect(stored.reservations).toEqual([]);
    expect(stored.visitor_counts).toEqual([]);
    expect(stored.questions).toEqual([]);
  });

  it("R-019: a text request with the Workers AI share spent still gets tier fallback (S-9 changes images only)", async () => {
    await setLimits(DEV, { "share.workers-ai": 0 });
    const answer = await call(DEV, "reserve", { body: simple({ label: "hard" }) });
    expect(answer.body).toMatchObject({ tier: "fallback", fallback_allowed: false, refused: null });
  });

  it("R-019: an embedding has no fallback: with the Workers AI share spent it is refused: daily", async () => {
    await setLimits(DEV, { "share.workers-ai": 0 });
    const answer = await call(DEV, "reserve", {
      body: { id: crypto.randomUUID(), kind: "embed", tokens_in_estimate: 1000, tokens_out_max: 0 },
    });
    expect(answer.body).toMatchObject({ tier: null, refused: "daily" });
  });

  it("R-022: the development Worker ignores a visitor and a question", async () => {
    await setLimits(DEV, { "visitor.limit": 1, "visitor.calls_per_question": 1 });
    const question = crypto.randomUUID();
    for (let i = 0; i < 3; i++) {
      for (const extra of [{}, { question }, { question: crypto.randomUUID() }]) {
        const answer = await call(DEV, "reserve", {
          body: simple({ visitor: VISITOR, tokens_in_estimate: 100, tokens_out_max: 100, ...extra }),
        });
        expect(answer.body.refused).toBeNull();
      }
    }
    const stored = await dump(env.DB);
    expect(stored.visitor_counts).toEqual([]);
    expect(stored.questions).toEqual([]);
    expect(stored.salts).toEqual([]);
    expect(stored.reservations.every((r) => r.question === null && r.visitor_hmac === null)).toBe(true);
  });

  it("R-022: a visitor at the limit with every share spent is refused: daily, not visitor", async () => {
    await setLimits(PROD, { "visitor.limit": 1, "share.workers-ai": 10, "share.openrouter": 0 });
    const body = () => simple({ visitor: VISITOR, question: crypto.randomUUID() });
    expect((await call(PROD, "reserve", { body: body() })).body.tier).toBe("primary");
    expect((await call(PROD, "reserve", { body: body() })).body.refused).toBe("daily");
  });

  it("R-022: a question at its 6 calls with every share spent is refused: daily, not question", async () => {
    await setLimits(PROD, { "visitor.calls_per_question": 1, "share.workers-ai": 10, "share.openrouter": 0 });
    const question = crypto.randomUUID();
    expect((await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question }) })).body.tier).toBe("primary");
    expect((await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question }) })).body.refused).toBe("daily");
    await setLimits(PROD, { "visitor.calls_per_question": 1 });
    expect((await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question }) })).body.refused).toBe("question");
  });

  it("R-022: NOT_A_VISITOR is not counted against any visitor", async () => {
    await setLimits(PROD, { "visitor.limit": 1 });
    for (let i = 0; i < 3; i++) {
      const answer = await call(PROD, "reserve", {
        body: simple({ visitor: NOT_A_VISITOR, tokens_in_estimate: 100, tokens_out_max: 100 }),
      });
      expect(answer.body.tier).toBe("primary");
    }
    expect((await dump(env.DB_PROD)).visitor_counts).toEqual([]);
  });

  it("R-022: a call refused by the daily share uses up neither the visitor's questions nor the question's calls", async () => {
    await setLimits(PROD, { "share.workers-ai": 0, "share.openrouter": 0 });
    const question = crypto.randomUUID();
    for (let i = 0; i < 12; i++) {
      expect((await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question: crypto.randomUUID() }) })).body.refused).toBe("daily");
      expect((await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question }) })).body.refused).toBe("daily");
    }
    const stored = await dump(env.DB_PROD);
    expect(stored.visitor_counts).toEqual([]);
    expect(stored.questions).toEqual([]);
  });

  it("R-022: a visitor at the limit on one day is answered again the next day", async () => {
    await setLimits(PROD, { "visitor.limit": 2 });
    const body = () => simple({ visitor: VISITOR, question: crypto.randomUUID(), tokens_in_estimate: 100, tokens_out_max: 100 });
    await call(PROD, "reserve", { body: body(), now: DAY1 });
    await call(PROD, "reserve", { body: body(), now: DAY1 });
    expect((await call(PROD, "reserve", { body: body(), now: DAY1 })).body.refused).toBe("visitor");
    expect((await call(PROD, "reserve", { body: body(), now: DAY2 })).body).toMatchObject({
      day: "2026-03-11",
      tier: "primary",
      refused: null,
    });
  });

  it("R-023: the daily cap reached on one day is lifted the next day", async () => {
    await setLimits(PROD, { "share.workers-ai": 10, "share.openrouter": 0 });
    const body = () => simple({ visitor: NOT_A_VISITOR });
    expect((await call(PROD, "reserve", { body: body(), now: DAY1 })).body.tier).toBe("primary");
    expect((await call(PROD, "reserve", { body: body(), now: DAY1 })).body.refused).toBe("daily");
    expect((await call(PROD, "reserve", { body: body(), now: DAY2 })).body.tier).toBe("primary");
  });

  it("R-048: development's spent share does not refuse a production call", async () => {
    await setLimits(DEV, { "share.workers-ai": 0, "share.openrouter": 0 });
    await setLimits(PROD);
    expect((await call(DEV, "reserve", { body: simple() })).body.refused).toBe("daily");
    expect((await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question: crypto.randomUUID() }) })).body.tier).toBe("primary");
  });

  it("R-025: usage is counted in each environment's own store and read back as one total each", async () => {
    await setLimits(DEV);
    await setLimits(PROD);
    await call(DEV, "reserve", { body: simple() });
    await call(DEV, "reserve", { body: simple() });
    await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question: crypto.randomUUID() }) });
    const day = todayUtc();
    const dev = await call(DEV, "usage", { query: { day } });
    const prod = await call(PROD, "usage", { query: { day } });
    expect(dev.body.env).toBe("dev");
    expect(prod.body.env).toBe("prod");
    expect(dev.body.usage.find((u: any) => u.provider === "workers-ai").reserved).toBe(20);
    expect(prod.body.usage.find((u: any) => u.provider === "workers-ai").reserved).toBe(10);
    const month = await call(DEV, "usage", { query: { month: day.slice(0, 7) } });
    expect(month.body.usage).toEqual(dev.body.usage);
  });

  it("R-025: usage needs exactly one of day or month", async () => {
    expect((await call(DEV, "usage")).body.field).toBe("day");
    expect((await call(DEV, "usage", { query: { day: "2026-02-30" } })).body.field).toBe("day");
    expect((await call(DEV, "usage", { query: { month: "2026-13" } })).body.field).toBe("month");
  });
});

describe("concurrency", () => {
  it("R-023: 20 reserve calls at once against room for 10 grant exactly 10", async () => {
    await setLimits(DEV, { "share.workers-ai": 100, "share.openrouter": 0 });
    const answers = await Promise.all(
      Array.from({ length: 20 }, () => call(DEV, "reserve", { body: simple() })),
    );
    expect(answers.every((a) => a.status === 200)).toBe(true);
    expect(answers.filter((a) => a.body.tier === "primary")).toHaveLength(10);
    expect(answers.filter((a) => a.body.refused === "daily")).toHaveLength(10);
    const stored = await dump(env.DB);
    expect(stored.reservations).toHaveLength(10);
    expect(stored.usage.find((u) => u.provider === "workers-ai")).toMatchObject({ reserved: 100 });
  });

  it("R-022: 20 new questions of one visitor at once, on a fresh instance, with room for 10, let exactly 10 through", async () => {
    await setLimits(PROD, { "share.workers-ai": 100000, "share.openrouter": 0 });
    forgetMemory(); // every call also races for the day's salt
    const answers = await Promise.all(
      Array.from({ length: 20 }, () =>
        call(PROD, "reserve", { body: simple({ visitor: VISITOR, question: crypto.randomUUID() }) }),
      ),
    );
    expect(answers.every((a) => a.status === 200)).toBe(true);
    expect(answers.filter((a) => a.body.tier === "primary")).toHaveLength(10);
    expect(answers.filter((a) => a.body.refused === "visitor")).toHaveLength(10);
    const stored = await dump(env.DB_PROD);
    expect(stored.salts).toHaveLength(1);
    expect(stored.visitor_counts).toEqual([
      { day: todayUtc(), visitor_hmac: expect.stringMatching(/^[0-9a-f]{64}$/), n: 10 },
    ]);
    expect(stored.questions).toHaveLength(10);
    expect(stored.questions.every((q) => q.calls === 1)).toBe(true);
    expect(stored.reservations).toHaveLength(10);
  });

  it("R-022: 20 calls of one question at once, on a fresh instance, let exactly 6 through", async () => {
    await setLimits(PROD, { "share.workers-ai": 100000, "share.openrouter": 0 });
    forgetMemory();
    const question = crypto.randomUUID();
    const answers = await Promise.all(
      Array.from({ length: 20 }, () => call(PROD, "reserve", { body: simple({ visitor: VISITOR, question }) })),
    );
    expect(answers.every((a) => a.status === 200)).toBe(true);
    expect(answers.filter((a) => a.body.tier === "primary")).toHaveLength(6);
    expect(answers.filter((a) => a.body.refused === "question")).toHaveLength(14);
    const stored = await dump(env.DB_PROD);
    expect(stored.visitor_counts.map((v) => v.n)).toEqual([1]);
    expect(stored.questions).toEqual([
      { day: todayUtc(), visitor_hmac: expect.stringMatching(/^[0-9a-f]{64}$/), question, calls: 6 },
    ]);
    expect(stored.reservations).toHaveLength(6);
  });

  it("R-022: a visitor at 9 questions sending 10 calls of an open question and 10 new questions at once gets 5 and 1", async () => {
    await setLimits(PROD, { "share.workers-ai": 100000, "share.openrouter": 0 });
    for (let i = 0; i < 8; i++) await call(PROD, "reserve", { body: ask(VISITOR, crypto.randomUUID()) });
    const open = crypto.randomUUID();
    await call(PROD, "reserve", { body: ask(VISITOR, open) });
    const answers = await Promise.all([
      ...Array.from({ length: 10 }, () => call(PROD, "reserve", { body: ask(VISITOR, open) })),
      ...Array.from({ length: 10 }, () => call(PROD, "reserve", { body: ask(VISITOR, crypto.randomUUID()) })),
    ]);
    const ofOpen = answers.slice(0, 10);
    const ofNew = answers.slice(10);
    expect(ofOpen.filter((a) => a.body.tier === "primary")).toHaveLength(5);
    expect(ofOpen.filter((a) => a.body.refused === "question")).toHaveLength(5);
    expect(ofNew.filter((a) => a.body.tier === "primary")).toHaveLength(1);
    expect(ofNew.filter((a) => a.body.refused === "visitor")).toHaveLength(9);
    const stored = await dump(env.DB_PROD);
    expect(stored.visitor_counts.map((v) => v.n)).toEqual([10]);
    expect(stored.questions.find((q) => q.question === open)?.calls).toBe(6);
  });
});

describe("settle", () => {
  it("R-023: settle of a reservation of an earlier day is not known and changes nothing", async () => {
    await setLimits(DEV);
    const body = simple();
    await call(DEV, "reserve", { body, now: DAY1 });
    const before = await dump(env.DB);
    const answer = await call(DEV, "settle", { body: { id: body.id, outcome: "failed" }, now: DAY2 });
    expect(answer.body).toMatchObject({ known: false });
    // The day batch of DAY2 removed DAY1's reservation; usage is as it was.
    expect((await dump(env.DB)).usage).toEqual(before.usage);
  });

  it("R-019: answered by Workers AI with a model the store has no rate for counts what was reserved", async () => {
    await setLimits(DEV);
    const body = simple();
    await call(DEV, "reserve", { body });
    const answer = await call(DEV, "settle", {
      body: { id: body.id, outcome: "answered", provider: "workers-ai", model: "workers-ai/@cf/example/unpriced", tokens_in: 1, tokens_out: 1 },
    });
    expect(answer.body).toEqual({ env: "dev", known: true, units_used: 10 });
  });
});

describe("the visitor's address (R-053)", () => {
  it("R-053: no stored row contains a visitor's address, only its HMAC", async () => {
    await setLimits(PROD);
    for (const visitor of [VISITOR, VISITOR_V6]) {
      const body = ask(visitor, crypto.randomUUID());
      await call(PROD, "reserve", { body });
      await call(PROD, "reserve", { body: ask(visitor, crypto.randomUUID()) });
      await call(PROD, "settle", { body: { id: body.id, outcome: "failed" } });
    }
    const stored = JSON.stringify(await dump(env.DB_PROD));
    expect(stored).not.toContain(VISITOR);
    expect(stored).not.toContain("203.0.113");
    expect(stored).not.toContain("2001:db8");
    const all = await dump(env.DB_PROD);
    expect(all.visitor_counts).toHaveLength(2);
    expect(all.questions).toHaveLength(2);
    for (const row of [...all.visitor_counts, ...all.questions]) expect(row.visitor_hmac).toMatch(/^[0-9a-f]{64}$/);
  });

  it("R-053: the same visitor has a different hash on another day, and the earlier day's salt no longer exists", async () => {
    await setLimits(PROD);
    await call(PROD, "reserve", { body: ask(VISITOR, crypto.randomUUID()), now: DAY1 });
    const first = await dump(env.DB_PROD);
    expect(first.salts).toHaveLength(1);
    const salt1 = first.salts[0].salt;
    const hash1 = first.visitor_counts[0].visitor_hmac;

    await call(PROD, "reserve", { body: ask(VISITOR, crypto.randomUUID()), now: DAY2 });
    const second = await dump(env.DB_PROD);
    expect(second.salts).toEqual([{ day: "2026-03-11", salt: expect.stringMatching(/^[0-9a-f]{64}$/) }]);
    expect(second.salts[0].salt).not.toBe(salt1);
    expect(JSON.stringify(second)).not.toContain(salt1);
    expect(second.visitor_counts).toHaveLength(1);
    expect(second.visitor_counts[0].day).toBe("2026-03-11");
    expect(second.visitor_counts[0].visitor_hmac).not.toBe(hash1);
    expect(second.reservations.every((r) => r.day === "2026-03-11")).toBe(true);
  });

  it("R-053: purge deletes earlier days' salts, visitor rows, questions and reservations, and keeps today's", async () => {
    await setLimits(PROD);
    await call(PROD, "reserve", { body: ask(VISITOR, crypto.randomUUID()), now: DAY1 });
    await call(PROD, "reserve", { body: ask("203.0.113.8", crypto.randomUUID()), now: DAY1 });
    forgetMemory(); // a fresh instance: the next call is the purge itself
    const answer = await call(PROD, "purge", { now: DAY2 });
    expect(answer.body).toEqual({
      env: "prod",
      day: "2026-03-11",
      deleted: { salts: 1, visitor_counts: 2, questions: 2, reservations: 2 },
    });
    const stored = await dump(env.DB_PROD);
    expect(stored.salts.map((s) => s.day)).toEqual(["2026-03-11"]);
    expect(stored.visitor_counts).toEqual([]);
    expect(stored.questions).toEqual([]);
    expect(stored.reservations).toEqual([]);
    // Usage is kept in production until the month's record is written.
    expect(stored.usage.map((u) => u.day)).toEqual(["2026-03-10", "2026-03-10"]);
    // A second purge on the same day finds nothing more.
    expect((await call(PROD, "purge", { now: DAY2 })).body.deleted).toEqual({
      salts: 0,
      visitor_counts: 0,
      questions: 0,
      reservations: 0,
    });
  });

  it("R-053: purge by a warm instance whose memory holds an earlier day's salt still deletes it", async () => {
    await setLimits(PROD);
    await call(PROD, "reserve", { body: ask(VISITOR, crypto.randomUUID()), now: DAY1 });
    const answer = await call(PROD, "purge", { now: DAY2 });
    expect(answer.body.deleted).toMatchObject({ salts: 1, visitor_counts: 1, questions: 1 });
  });

  it("R-053: the development store keeps no salt; its purge drops usage older than the previous month", async () => {
    await setLimits(DEV);
    await call(DEV, "reserve", { body: simple(), now: new Date("2026-01-15T12:00:00Z") });
    await call(DEV, "reserve", { body: simple(), now: new Date("2026-02-15T12:00:00Z") });
    const answer = await call(DEV, "purge", { now: new Date("2026-03-11T00:05:00Z") });
    expect(answer.body.deleted).toEqual({ salts: 0, visitor_counts: 0, questions: 0, reservations: 1, usage: 2 });
    const stored = await dump(env.DB);
    expect(stored.salts).toEqual([]);
    expect(stored.usage.map((u) => u.day)).toEqual(["2026-02-15", "2026-02-15"]);
  });
});

describe("limits (R-018)", () => {
  it("R-018: a limits call replaces the whole set", async () => {
    await setLimits(DEV);
    await setLimits(DEV, { "rate_in.workers-ai/@cf/example/named": null, "rate_out.workers-ai/@cf/example/named": null });
    const names = (await dump(env.DB)).limits.map((l) => l.name);
    expect(names).not.toContain("rate_in.workers-ai/@cf/example/named");
    expect(names).toHaveLength(20);
  });

  it("R-018: visitor.calls_per_question is required and must be a whole number of at least 1", async () => {
    for (const [value, status] of [[undefined, 400], [0, 400], [-1, 400], [2.5, 400], ["6", 400], [1, 200], [6, 200]] as const) {
      const limits: Record<string, unknown> = { ...BASE_LIMITS, "visitor.calls_per_question": value };
      if (value === undefined) delete limits["visitor.calls_per_question"];
      const answer = await call(DEV, "limits", { body: { limits } });
      expect(answer.status, String(value)).toBe(status);
      if (status === 400) expect(answer.body.field).toBe("limits.visitor.calls_per_question");
    }
  });

  it("R-056: limits stored without visitor.calls_per_question (as a version 1 store holds them) make reserve fail closed", async () => {
    await setLimits(PROD);
    await env.DB_PROD.prepare("delete from limits where name = 'visitor.calls_per_question'").run();
    for (const body of [ask(VISITOR, crypto.randomUUID()), simple({ visitor: NOT_A_VISITOR })]) {
      const answer = await call(PROD, "reserve", { body });
      expect(answer).toMatchObject({ status: 500, body: { error: "store_error" } });
    }
    const stored = await dump(env.DB_PROD);
    expect(stored.reservations).toEqual([]);
    expect(stored.questions).toEqual([]);
  });

  it("R-018: a model without both rates is refused, naming the missing rate", async () => {
    const answer = await call(DEV, "limits", {
      body: { limits: { "rate_in.workers-ai/@cf/example/x": 1 } },
    });
    expect(answer.status).toBe(400);
    const lone = await call(DEV, "limits", {
      body: {
        limits: {
          ...BASE_LIMITS,
          "rate_in.workers-ai/@cf/example/x": 1,
        },
      },
    });
    expect(lone.body.field).toBe("limits.rate_out.workers-ai/@cf/example/x");
    expect((await dump(env.DB)).limits).toEqual([]);
  });
});

describe("record (R-030)", () => {
  it("R-030: record deletes that month's usage rows only", async () => {
    await setLimits(PROD);
    await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question: crypto.randomUUID() }), now: new Date("2026-01-20T10:00:00Z") });
    await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question: crypto.randomUUID() }), now: new Date("2026-02-01T10:00:00Z") });
    const answer = await call(PROD, "record", {
      body: { month: "2026-01", monthly: [{ provider: "cloudflare", usd: 0, usage: 10, source: "count store" }] },
    });
    expect(answer.body).toEqual({ env: "prod", written: 1, usage_deleted: 2 });
    expect((await dump(env.DB_PROD)).usage.map((u) => u.day)).toEqual(["2026-02-01", "2026-02-01"]);
  });

  it("R-030: a 409 for a month already recorded writes nothing and deletes nothing", async () => {
    await setLimits(PROD);
    const record = { month: "2026-03", monthly: [{ provider: "cloudflare", usd: 0, usage: 1, source: "x" }] };
    expect((await call(PROD, "record", { body: record })).status).toBe(200);
    await call(PROD, "reserve", { body: simple({ visitor: VISITOR, question: crypto.randomUUID() }), now: new Date("2026-03-20T10:00:00Z") });
    const before = await dump(env.DB_PROD);
    const again = await call(PROD, "record", {
      body: { ...record, monthly: [{ provider: "openrouter", usd: 0, usage: 1, source: "y" }], service_memory: [{ service: "s", budget_mb: 1, peak_mb: 1 }] },
    });
    expect(again.status).toBe(409);
    expect(await dump(env.DB_PROD)).toEqual(before);
  });

  it("R-030: a provider named twice is refused", async () => {
    const answer = await call(PROD, "record", {
      body: {
        month: "2026-04",
        monthly: [
          { provider: "a", usd: 0, usage: 1, source: "x" },
          { provider: "a", usd: 1, usage: 1, source: "x" },
        ],
      },
    });
    expect(answer).toMatchObject({ status: 400, body: { field: "monthly" } });
  });
});

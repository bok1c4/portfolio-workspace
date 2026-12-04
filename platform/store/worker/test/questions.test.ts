// The per-visitor limit counted in questions (R-022 as amended by S-8,
// 2026-12-04; design task T-25), in the Worker's local runtime. One test per
// acceptance criterion of R-022, named by it, plus the input checks and what
// the store holds (R-053, R-056). The concurrency tests are in
// worker.test.ts, the shared examples in examples.test.ts.
import { env } from "cloudflare:test";
import { beforeEach, describe, expect, it } from "vitest";
import { forgetMemory, NOT_A_VISITOR } from "../src/calls";
import { ask, call, dump, freshStores, PROD, setLimits, simple, todayUtc } from "./helpers";

const VISITOR = "203.0.113.7"; // documentation range (RFC 5737)
const OTHER = "203.0.113.8";
const DAY1 = new Date("2026-03-10T23:59:00Z");
const DAY2 = new Date("2026-03-11T00:01:00Z");

const uuid = () => crypto.randomUUID();

beforeEach(async () => {
  await freshStores();
  await setLimits(PROD); // visitor.limit 10, visitor.calls_per_question 6
});

async function reserve(body: Record<string, unknown>, now?: Date) {
  return call(PROD, "reserve", { body, now });
}

// The visitor asks n questions of one call each; returns their call ids.
async function questions(n: number, visitor = VISITOR, now?: Date): Promise<string[]> {
  const ids: string[] = [];
  for (let i = 0; i < n; i++) {
    const body = ask(visitor, uuid());
    expect((await reserve(body, now)).body.tier).toBe("primary");
    ids.push(body.id as string);
  }
  return ids;
}

async function visitorCount(): Promise<number[]> {
  return (await dump(env.DB_PROD)).visitor_counts.map((v) => v.n as number);
}

// Workers AI units reserved or used today.
async function usageReserved(): Promise<number> {
  const rows = (await dump(env.DB_PROD)).usage.filter((r) => r.provider === "workers-ai");
  return rows.reduce((n, r) => n + (r.reserved as number) + (r.used as number), 0);
}

describe("R-022 acceptance criteria (S-8)", () => {
  it("R-022: a visitor with fewer than 10 questions asks one: its counted calls are answered up to and including the sixth", async () => {
    await questions(9);
    const q = uuid();
    for (let i = 1; i <= 6; i++) {
      expect((await reserve(ask(VISITOR, q))).body, `call ${i}`).toMatchObject({ tier: "primary", refused: null });
    }
    expect(await visitorCount()).toEqual([10]);
  });

  it("R-022: the seventh counted call of a question is refused: question, reserves nothing and leaves the visitor's count as it was", async () => {
    const q = uuid();
    for (let i = 0; i < 6; i++) await reserve(ask(VISITOR, q));
    const before = await dump(env.DB_PROD);
    const answer = await reserve(ask(VISITOR, q));
    expect(answer).toEqual({
      status: 200,
      body: {
        env: "prod",
        day: todayUtc(),
        tier: null,
        fallback_allowed: false,
        units_reserved: 0,
        refused: "question",
        quota_codes: [3036, "example-quota-code"],
      },
    });
    // Nothing was reserved, so no model may be called; nothing changed.
    expect(await dump(env.DB_PROD)).toEqual(before);
    expect(await visitorCount()).toEqual([1]);
  });

  it("R-022: a visitor who asked 10 questions is refused an eleventh at its first call: visitor, and nothing is written", async () => {
    await questions(10);
    const before = await dump(env.DB_PROD);
    const answer = await reserve(ask(VISITOR, uuid()));
    expect(answer.body).toMatchObject({ tier: null, units_reserved: 0, refused: "visitor" });
    expect(await dump(env.DB_PROD)).toEqual(before);
  });

  it("R-022: a visitor who asked 10 questions can still make further calls of one of them, within its 6", async () => {
    const open = uuid();
    await reserve(ask(VISITOR, open));
    await questions(9);
    expect((await reserve(ask(VISITOR, uuid()))).body.refused).toBe("visitor");
    for (let i = 2; i <= 6; i++) {
      expect((await reserve(ask(VISITOR, open))).body.tier, `call ${i}`).toBe("primary");
    }
    expect((await reserve(ask(VISITOR, open))).body.refused).toBe("question");
    expect(await visitorCount()).toEqual([10]);
  });

  it("R-022: another visitor's question is answered while one visitor is at 10", async () => {
    await questions(10);
    expect((await reserve(ask(VISITOR, uuid()))).body.refused).toBe("visitor");
    expect((await reserve(ask(OTHER, uuid()))).body).toMatchObject({ tier: "primary", refused: null });
  });

  it("R-022: a visitor at 10 questions on one day is answered again when the next day begins", async () => {
    await questions(10, VISITOR, DAY1);
    expect((await reserve(ask(VISITOR, uuid()), DAY1)).body.refused).toBe("visitor");
    expect((await reserve(ask(VISITOR, uuid()), DAY2)).body).toMatchObject({ day: "2026-03-11", tier: "primary" });
  });

  it("R-022: 6 questions in one demo and 4 in another make 10; one more in either demo is refused", async () => {
    // The store sees no demo: each demo's service makes its own questions
    // for the same visitor, and all count in one count per address.
    const demoA = Array.from({ length: 6 }, uuid);
    const demoB = Array.from({ length: 4 }, uuid);
    for (const q of [...demoA, ...demoB]) expect((await reserve(ask(VISITOR, q))).body.tier).toBe("primary");
    expect((await reserve(ask(VISITOR, uuid()))).body.refused).toBe("visitor"); // demo A
    expect((await reserve(ask(VISITOR, uuid()))).body.refused).toBe("visitor"); // demo B
  });

  it("R-022: a question of one demo at 6 calls does not stop another demo's call for the same visitor, a call of another question", async () => {
    const demoA = uuid();
    for (let i = 0; i < 6; i++) await reserve(ask(VISITOR, demoA));
    expect((await reserve(ask(VISITOR, demoA))).body.refused).toBe("question");
    const demoB = uuid();
    expect((await reserve(ask(VISITOR, demoB))).body).toMatchObject({ tier: "primary", refused: null });
    const stored = await dump(env.DB_PROD);
    expect(stored.questions.map((q) => [q.question, q.calls]).sort()).toEqual([[demoA, 6], [demoB, 1]].sort());
    expect(await visitorCount()).toEqual([2]);
  });

  for (const outcome of ["refused", "failed", "not_sent"] as const) {
    it(`R-022: a call settled ${outcome} does not count toward its question's 6`, async () => {
      const q = uuid();
      const ids: string[] = [];
      for (let i = 0; i < 6; i++) {
        const body = ask(VISITOR, q);
        await reserve(body);
        ids.push(body.id as string);
      }
      expect((await reserve(ask(VISITOR, q))).body.refused).toBe("question");
      const settled = await call(PROD, "settle", { body: { id: ids[2], outcome } });
      expect(settled.body).toEqual({ env: "prod", known: true, units_used: 0 });
      expect((await dump(env.DB_PROD)).questions.map((r) => r.calls)).toEqual([5]);
      expect((await reserve(ask(VISITOR, q))).body.tier).toBe("primary");
      expect((await reserve(ask(VISITOR, q))).body.refused).toBe("question");
      expect(await visitorCount()).toEqual([1]);
    });
  }

  it("R-022: a call refused by a limit does not count toward its question's 6 or the visitor's 10", async () => {
    const q = uuid();
    for (let i = 0; i < 6; i++) await reserve(ask(VISITOR, q));
    for (let i = 0; i < 5; i++) expect((await reserve(ask(VISITOR, q))).body.refused).toBe("question");
    await questions(9);
    for (let i = 0; i < 5; i++) expect((await reserve(ask(VISITOR, uuid()))).body.refused).toBe("visitor");
    const stored = await dump(env.DB_PROD);
    expect(stored.questions.find((r) => r.question === q)?.calls).toBe(6);
    expect(stored.visitor_counts.map((v) => v.n)).toEqual([10]);
    expect(stored.reservations).toHaveLength(15);
  });

  it("R-022: a question none of whose calls was answered is given back to the visitor's 10 and its row deleted", async () => {
    await questions(9);
    const q = uuid();
    const calls = [ask(VISITOR, q), ask(VISITOR, q), ask(VISITOR, q)];
    for (const body of calls) await reserve(body);
    expect(await visitorCount()).toEqual([10]);
    expect((await reserve(ask(VISITOR, uuid()))).body.refused).toBe("visitor");
    const outcomes = ["failed", "refused", "not_sent"] as const;
    for (const [i, body] of calls.entries()) {
      await call(PROD, "settle", { body: { id: body.id, outcome: outcomes[i] } });
      // The question is given back only with its last call.
      expect(await visitorCount(), `after ${i + 1} settled`).toEqual([i < 2 ? 10 : 9]);
    }
    const stored = await dump(env.DB_PROD);
    expect(stored.questions.some((r) => r.question === q)).toBe(false);
    expect((await reserve(ask(VISITOR, uuid()))).body.tier).toBe("primary");
  });

  it("R-022: a question with an answered call stays counted when its other calls fail", async () => {
    await questions(9);
    const q = uuid();
    const answered = ask(VISITOR, q);
    const failed = ask(VISITOR, q);
    await reserve(answered);
    await reserve(failed);
    await call(PROD, "settle", {
      body: { id: answered.id, outcome: "answered", provider: "workers-ai", model: "workers-ai/@cf/example/simple", tokens_in: 100, tokens_out: 100 },
    });
    await call(PROD, "settle", { body: { id: failed.id, outcome: "failed" } });
    expect(await visitorCount()).toEqual([10]);
    expect((await dump(env.DB_PROD)).questions.find((r) => r.question === q)?.calls).toBe(1);
    expect((await reserve(ask(VISITOR, uuid()))).body.refused).toBe("visitor");
  });

  it("R-022: settling the same call twice gives its place back once", async () => {
    const q = uuid();
    const a = ask(VISITOR, q);
    await reserve(a);
    await reserve(ask(VISITOR, q));
    expect((await call(PROD, "settle", { body: { id: a.id, outcome: "failed" } })).body.known).toBe(true);
    expect((await call(PROD, "settle", { body: { id: a.id, outcome: "failed" } })).body.known).toBe(false);
    const stored = await dump(env.DB_PROD);
    expect(stored.questions.map((r) => r.calls)).toEqual([1]);
    expect(stored.visitor_counts.map((v) => v.n)).toEqual([1]);
  });

  it("R-022: reserving the same call twice counts it once in its question and the question once for the visitor", async () => {
    const body = ask(VISITOR, uuid());
    expect((await reserve(body)).body.tier).toBe("primary");
    expect((await reserve(body)).body.tier).toBe("primary");
    const stored = await dump(env.DB_PROD);
    expect(stored.questions.map((r) => r.calls)).toEqual([1]);
    expect(stored.visitor_counts.map((v) => v.n)).toEqual([1]);
    expect(stored.reservations).toHaveLength(1);
  });

  it("R-022: a question still being handled at 00:00 UTC is a new question on the new day, its call the first of it", async () => {
    const q = uuid();
    const late = ask(VISITOR, q);
    for (let i = 0; i < 5; i++) await reserve(ask(VISITOR, q), DAY1);
    await reserve(late, DAY1);
    expect((await reserve(ask(VISITOR, q), DAY1)).body.refused).toBe("question");
    const answer = await reserve(ask(VISITOR, q), DAY2);
    expect(answer.body).toMatchObject({ day: "2026-03-11", tier: "primary", refused: null });
    const stored = await dump(env.DB_PROD);
    expect(stored.questions).toEqual([
      { day: "2026-03-11", visitor_hmac: expect.stringMatching(/^[0-9a-f]{64}$/), question: q, calls: 1 },
    ]);
    expect(stored.visitor_counts).toEqual([
      { day: "2026-03-11", visitor_hmac: expect.stringMatching(/^[0-9a-f]{64}$/), n: 1 },
    ]);
    // A give-back of the earlier day changes nothing on the new day.
    expect((await call(PROD, "settle", { body: { id: late.id, outcome: "failed" }, now: DAY2 })).body.known).toBe(false);
    const after = await dump(env.DB_PROD);
    expect(after.questions.map((r) => r.calls)).toEqual([1]);
    expect(after.visitor_counts.map((v) => v.n)).toEqual([1]);
    // It has its own 6 calls on the new day.
    for (let i = 2; i <= 6; i++) expect((await reserve(ask(VISITOR, q), DAY2)).body.tier).toBe("primary");
    expect((await reserve(ask(VISITOR, q), DAY2)).body.refused).toBe("question");
  });

  it("R-022: a visitor who asked 10 questions is not refused an embedding by this limit", async () => {
    await questions(10);
    const answer = await reserve({ id: uuid(), kind: "embed", tokens_in_estimate: 1000, tokens_out_max: 0 });
    expect(answer.body).toMatchObject({ tier: "primary", refused: null });
    expect(await visitorCount()).toEqual([10]);
  });
});

describe("questions: input (R-022)", () => {
  it("R-022: in production an address with no question, a question that is not a UUID, and a question with NOT_A_VISITOR are 400 naming question", async () => {
    for (const body of [
      simple({ visitor: VISITOR }),
      simple({ visitor: VISITOR, question: "not-a-uuid" }),
      simple({ visitor: VISITOR, question: 42 }),
      simple({ visitor: NOT_A_VISITOR, question: uuid() }),
    ]) {
      const answer = await reserve(body);
      expect(answer.status, JSON.stringify(body)).toBe(400);
      expect(answer.body).toMatchObject({ env: "prod", error: "bad_input", field: "question" });
      expect(JSON.stringify(answer.body)).not.toContain(VISITOR);
    }
    expect((await reserve(simple({ question: uuid() }))).body.field).toBe("visitor");
    expect((await reserve({ id: uuid(), kind: "embed", tokens_in_estimate: 10, tokens_out_max: 0, question: uuid() })).body.field).toBe("question");
    expect((await dump(env.DB_PROD)).reservations).toEqual([]);
  });

  it("R-022: NOT_A_VISITOR calls and embeddings belong to no question and are not counted", async () => {
    for (let i = 0; i < 12; i++) {
      expect((await reserve(simple({ visitor: NOT_A_VISITOR, tokens_in_estimate: 100, tokens_out_max: 100 }))).body.tier).toBe("primary");
      expect((await reserve({ id: uuid(), kind: "embed", tokens_in_estimate: 100, tokens_out_max: 0 })).body.tier).toBe("primary");
    }
    const stored = await dump(env.DB_PROD);
    expect(stored.questions).toEqual([]);
    expect(stored.visitor_counts).toEqual([]);
    expect(stored.reservations.every((r) => r.question === null && r.visitor_hmac === null)).toBe(true);
  });

  it("R-022: one identifier sent for two visitors makes two questions, each counted for its own visitor", async () => {
    const q = uuid();
    for (let i = 0; i < 6; i++) await reserve(ask(VISITOR, q));
    expect((await reserve(ask(VISITOR, q))).body.refused).toBe("question");
    expect((await reserve(ask(OTHER, q))).body.tier).toBe("primary");
    expect((await dump(env.DB_PROD)).questions.map((r) => r.calls).sort()).toEqual([1, 6]);
  });

  it("R-022: a question identifier is stored lower case, so its case does not make a second question", async () => {
    const q = uuid();
    for (let i = 0; i < 3; i++) await reserve(ask(VISITOR, q));
    for (let i = 0; i < 3; i++) await reserve(ask(VISITOR, q.toUpperCase()));
    expect((await reserve(ask(VISITOR, q))).body.refused).toBe("question");
    expect(await visitorCount()).toEqual([1]);
  });
});

describe("questions: what is stored (R-053, R-056)", () => {
  it("R-053: questions hold only the address's HMAC, never the address, and are purged with the day", async () => {
    await reserve(ask(VISITOR, uuid()), DAY1);
    await reserve(ask("2001:db8:85a3:8d3::", uuid()), DAY1);
    const day1 = await dump(env.DB_PROD);
    expect(day1.questions).toHaveLength(2);
    expect(JSON.stringify(day1)).not.toContain("203.0.113");
    expect(JSON.stringify(day1)).not.toContain("2001:db8");
    for (const r of day1.questions) expect(r.visitor_hmac).toMatch(/^[0-9a-f]{64}$/);
    forgetMemory();
    const purged = await call(PROD, "purge", { now: DAY2 });
    expect(purged.body.deleted).toMatchObject({ questions: 2, visitor_counts: 2, reservations: 2 });
    const day2 = await dump(env.DB_PROD);
    expect(day2.questions).toEqual([]);
    for (const r of day1.questions) expect(JSON.stringify(day2)).not.toContain(r.question as string);
  });

  it("R-056: the day's first call, not only the purge, deletes earlier days' questions", async () => {
    await reserve(ask(VISITOR, uuid()), DAY1);
    await reserve(simple({ visitor: NOT_A_VISITOR }), DAY2);
    expect((await dump(env.DB_PROD)).questions).toEqual([]);
  });

  it("R-056: a question's row records only the day, the HMAC, the random identifier and its count of calls", async () => {
    const q = uuid();
    await reserve(ask(VISITOR, q));
    const stored = await dump(env.DB_PROD);
    expect(Object.keys(stored.questions[0]).sort()).toEqual(["calls", "day", "question", "visitor_hmac"]);
    expect(stored.reservations[0].question).toBe(q);
  });

  it("R-056: a visitor with 4 questions today still has 4 after the Worker instance restarts", async () => {
    await questions(4);
    forgetMemory(); // a fresh instance holds nothing in memory
    await questions(6);
    expect((await reserve(ask(VISITOR, uuid()))).body.refused).toBe("visitor");
    expect(await usageReserved()).toBe(10);
  });
});

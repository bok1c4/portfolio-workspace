// The move from schema version 1 to 2 (T-25, S-8), in the Worker's local
// runtime: what scripts/deploy-count-store.sh does to the live development
// database on the first deploy of version 2. A database is built from
// fixtures/schema-v1.sql (schema.sql as it was at version 1), given rows as
// the version 1 Worker writes them, brought to version 2 the way the deploy
// script does (schema.sql, then migrations/0002-questions.sql only when its
// column is missing), and then served by this Worker.
import { env } from "cloudflare:test";
import { beforeEach, describe, expect, it } from "vitest";
import { forgetMemory } from "../src/calls";
import { SCHEMA_VERSION } from "../src/index";
import {
  applySchema,
  applySql,
  ask,
  bringToCurrent,
  call,
  DEV,
  dump,
  emptyDatabase,
  hasColumn,
  MIGRATION_SQL,
  migrationTarget,
  PROD,
  SCHEMA_V1_SQL,
  setLimits,
  shape,
  simple,
} from "./helpers";

const NOW = new Date("2026-03-10T12:00:00Z");
const TODAY = "2026-03-10";
const VISITOR = "203.0.113.7"; // documentation range (RFC 5737)
const SALT = "ab".repeat(32); // a made-up salt for the test
const OLD_RESERVATION = "11111111-2222-4333-8444-555555555555";

// The limits a version 1 store could hold: no visitor.calls_per_question.
const V1_LIMITS: [string, string][] = [
  ["share.workers-ai", "100"],
  ["share.openrouter", "2"],
  ["visitor.limit", "10"],
  ["model.simple", "workers-ai/@cf/example/simple"],
  ["rate_in.workers-ai/@cf/example/simple", "4000"],
  ["rate_out.workers-ai/@cf/example/simple", "6000"],
  ["quota_codes", "[3036]"],
];

async function hmacHex(saltHex: string, text: string): Promise<string> {
  const raw = new Uint8Array(saltHex.match(/../g)!.map((h) => parseInt(h, 16)));
  const key = await crypto.subtle.importKey("raw", raw, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(text));
  return [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// A database as the version 1 Worker left it: its tables, today's usage with
// one open reservation, limits without visitor.calls_per_question, and in
// production a salt and a visitor counted at 10 calls.
async function versionOne(db: D1Database, prod: boolean): Promise<void> {
  await emptyDatabase(db);
  await applySql(db, SCHEMA_V1_SQL);
  const hmac = prod ? await hmacHex(SALT, VISITOR) : null;
  await db.batch([
    db.prepare("insert into usage (day, provider, reserved, used) values (?1, 'workers-ai', 10, 30), (?1, 'openrouter', 1, 0)").bind(TODAY),
    db
      .prepare("insert into reservations (id, day, visitor_hmac, wai_units, or_requests, applied) values (?1, ?2, ?3, 10, 1, 1)")
      .bind(OLD_RESERVATION, TODAY, hmac),
    ...V1_LIMITS.map(([n, v]) => db.prepare("insert into limits (name, value) values (?1, ?2)").bind(n, v)),
    ...(prod
      ? [
          db.prepare("insert into salts (day, salt) values (?1, ?2)").bind(TODAY, SALT),
          db.prepare("insert into visitor_counts (day, visitor_hmac, n) values (?1, ?2, 10)").bind(TODAY, hmac),
        ]
      : []),
  ]);
  forgetMemory();
}

beforeEach(async () => {
  for (const db of [env.DB, env.DB_PROD]) await emptyDatabase(db);
  forgetMemory();
});

describe("schema version 1 to 2", () => {
  it("R-056: the migration names the column it adds, and schema.sql and the Worker are at version 2", () => {
    expect(migrationTarget(MIGRATION_SQL)).toEqual({ table: "reservations", column: "question" });
    expect(SCHEMA_VERSION).toBe(2);
    expect(SCHEMA_V1_SQL).toMatch(/^-- schema_version: 1$/m);
  });

  it("R-056: a version 1 database with rows, brought to version 2, has the shape of one made from schema.sql and keeps its rows", async () => {
    await versionOne(env.DB, false);
    const before = await dump(env.DB); // version 1: no table `questions` yet
    expect(await hasColumn(env.DB, "reservations", "question")).toBe(false);
    expect(await bringToCurrent(env.DB)).toBe(true);
    expect(await hasColumn(env.DB, "reservations", "question")).toBe(true);

    await applySchema(env.DB_PROD); // an empty database made at version 2
    expect(await shape(env.DB)).toEqual(await shape(env.DB_PROD));

    const after = await dump(env.DB);
    expect(after.usage).toEqual(before.usage);
    expect(after.limits).toEqual(before.limits);
    expect(after.reservations).toEqual([{ ...before.reservations[0], question: null }]);
    expect(after.questions).toEqual([]);
  });

  it("R-056: bringing a database already at version 2 to version 2 again applies nothing and changes nothing", async () => {
    await versionOne(env.DB, false);
    expect(await bringToCurrent(env.DB)).toBe(true);
    const once = await dump(env.DB);
    const onceShape = await shape(env.DB);
    expect(await bringToCurrent(env.DB)).toBe(false);
    expect(await bringToCurrent(env.DB)).toBe(false);
    expect(await dump(env.DB)).toEqual(once);
    expect(await shape(env.DB)).toEqual(onceShape);

    await applySchema(env.DB_PROD); // made at version 2: never migrated
    expect(await bringToCurrent(env.DB_PROD)).toBe(false);
  });

  it("R-056: the migration applied directly to a database that has the column fails and changes nothing", async () => {
    await versionOne(env.DB, false);
    await bringToCurrent(env.DB);
    const before = await dump(env.DB);
    const beforeShape = await shape(env.DB);
    await expect(applySql(env.DB, MIGRATION_SQL)).rejects.toThrow(/duplicate column/i);
    expect(await dump(env.DB)).toEqual(before);
    expect(await shape(env.DB)).toEqual(beforeShape);
  });

  it("R-056: schema.sql alone applied to a version 1 database leaves it usable by the version 1 statements (the migration not yet applied)", async () => {
    // The deploy script applies schema.sql first. Between that and the
    // migration, the version 1 Worker still writes reservations naming its
    // own six columns; the new table changes nothing for it.
    await versionOne(env.DB, false);
    await applySchema(env.DB);
    expect(await hasColumn(env.DB, "reservations", "question")).toBe(false);
    await env.DB.prepare(
      "insert into reservations (id, day, visitor_hmac, wai_units, or_requests, applied) values ('22222222-2222-4333-8444-555555555555', ?1, null, 1, 0, 1)",
    )
      .bind(TODAY)
      .run();
    // And after the migration, the same version 1 insert still works; the
    // row's question is null.
    await bringToCurrent(env.DB);
    await env.DB.prepare(
      "insert into reservations (id, day, visitor_hmac, wai_units, or_requests, applied) values ('33333333-2222-4333-8444-555555555555', ?1, null, 1, 0, 1)",
    )
      .bind(TODAY)
      .run();
    const rows = (await dump(env.DB)).reservations;
    expect(rows).toHaveLength(3);
    expect(rows.every((r) => r.question === null)).toBe(true);
  });

  it("R-056: the version 2 Worker on the migrated development database: health 2, fails closed until the limits are written, then reserves and settles the old reservation", async () => {
    await versionOne(env.DB, false);
    await bringToCurrent(env.DB);
    expect(await call(DEV, "health")).toEqual({ status: 200, body: { env: "dev", schema: 2 } });

    // The version 1 limits lack visitor.calls_per_question: fail closed.
    const closed = await call(DEV, "reserve", { body: simple(), now: NOW });
    expect(closed).toMatchObject({ status: 500, body: { error: "store_error" } });

    await setLimits(DEV);
    const fresh = await call(DEV, "reserve", { body: simple(), now: NOW });
    expect(fresh.body).toMatchObject({ day: TODAY, tier: "primary", units_reserved: 10 });

    // The reservation the version 1 Worker made is settled as before.
    const settled = await call(DEV, "settle", { body: { id: OLD_RESERVATION, outcome: "failed" }, now: NOW });
    expect(settled.body).toEqual({ env: "dev", known: true, units_used: 0 });
    const usage = (await dump(env.DB)).usage;
    expect(usage.find((u) => u.provider === "workers-ai")).toMatchObject({ reserved: 10, used: 30 });
    expect(usage.find((u) => u.provider === "openrouter")).toMatchObject({ reserved: 1 });
  });

  it("R-022: on a migrated production database a visitor's version 1 count of 10 calls counts as 10 questions, and an old reservation never gives back a question", async () => {
    await versionOne(env.DB_PROD, true);
    await bringToCurrent(env.DB_PROD);
    await setLimits(PROD);

    // Read conservatively: at least as many questions as calls were made.
    const refused = await call(PROD, "reserve", { body: ask(VISITOR, crypto.randomUUID()), now: NOW });
    expect(refused.body.refused).toBe("visitor");

    // The old call belongs to no question: giving it back gives back usage
    // only, never a question (over-counts the visitor, never under-counts).
    const settled = await call(PROD, "settle", { body: { id: OLD_RESERVATION, outcome: "failed" }, now: NOW });
    expect(settled.body.known).toBe(true);
    const stored = await dump(env.DB_PROD);
    expect(stored.visitor_counts.map((v) => v.n)).toEqual([10]);
    expect(stored.questions).toEqual([]);

    // The next day purges it all as usual.
    const next = await call(PROD, "purge", { now: new Date("2026-03-11T00:05:00Z") });
    expect(next.body.deleted).toMatchObject({ visitor_counts: 1, salts: 1 });
    expect((await call(PROD, "reserve", { body: ask(VISITOR, crypto.randomUUID()), now: new Date("2026-03-11T00:06:00Z") })).body.tier).toBe("primary");
  });
});

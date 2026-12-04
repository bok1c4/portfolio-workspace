// Shared by the Worker's tests: fresh local stores built from ../schema.sql,
// the two environments, and one way to make a call.
import { env } from "cloudflare:test";
import { forgetMemory } from "../src/calls";
import { type Env, handle } from "../src/index";
import schemaText from "../../schema.sql?raw";
import baseLimitsFile from "../../examples/limits.json";

export const SCHEMA_SQL: string = schemaText;
export const BASE_LIMITS = baseLimitsFile.limits as Record<string, unknown>;

export const DEV: Env = { DB: env.DB, ENVIRONMENT: "dev", COUNT_STORE_SECRET: env.COUNT_STORE_SECRET };
export const PROD: Env = { DB: env.DB_PROD, ENVIRONMENT: "prod", COUNT_STORE_SECRET: env.PROD_SECRET };

export const TABLES = [
  "visitor_counts",
  "salts",
  "usage",
  "reservations",
  "limits",
  "record_figures",
  "monthly",
  "service_memory",
];

// The statements of schema.sql, comments removed. D1's exec() would split on
// lines, so each statement is prepared on its own instead.
export function schemaStatements(): string[] {
  return SCHEMA_SQL.split("\n")
    .map((line) => line.replace(/--.*$/, ""))
    .join("\n")
    .split(";")
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
}

export async function applySchema(db: D1Database): Promise<void> {
  await db.batch(schemaStatements().map((s) => db.prepare(s)));
}

// Both stores emptied and rebuilt from schema.sql, and the Worker's memory of
// the day's salt forgotten, as in a fresh instance.
export async function freshStores(): Promise<void> {
  for (const db of [env.DB, env.DB_PROD]) {
    await db.batch(TABLES.map((t) => db.prepare(`drop table if exists ${t}`)));
    await applySchema(db);
  }
  forgetMemory();
}

export interface Answer {
  status: number;
  body: Record<string, any>;
}

export interface CallOptions {
  body?: unknown;
  query?: Record<string, string>;
  auth?: "good" | "none" | "wrong" | string;
  now?: Date;
  method?: string;
  rawBody?: string;
}

const GETS = new Set(["usage", "month", "health"]);

export async function call(target: Env, name: string, opts: CallOptions = {}): Promise<Answer> {
  const url = new URL(`https://counts.example.test/v1/${name}`);
  for (const [k, v] of Object.entries(opts.query ?? {})) url.searchParams.set(k, v);
  const headers = new Headers({ "Content-Type": "application/json" });
  const auth = opts.auth ?? "good";
  if (auth === "good") headers.set("Authorization", `Bearer ${target.COUNT_STORE_SECRET}`);
  else if (auth === "wrong") headers.set("Authorization", "Bearer not-the-secret");
  else if (auth !== "none") headers.set("Authorization", auth);
  const method = opts.method ?? (GETS.has(name) ? "GET" : "POST");
  const body = method === "GET" ? undefined : (opts.rawBody ?? JSON.stringify(opts.body ?? {}));
  const response = await handle(new Request(url, { method, headers, body }), target, opts.now ?? new Date());
  return { status: response.status, body: (await response.json()) as Record<string, any> };
}

export async function setLimits(target: Env, overrides: Record<string, unknown> = {}): Promise<void> {
  const limits: Record<string, unknown> = { ...BASE_LIMITS };
  for (const [k, v] of Object.entries(overrides)) {
    if (v === null) delete limits[k];
    else limits[k] = v;
  }
  const answer = await call(target, "limits", { body: { limits } });
  if (answer.status !== 200) throw new Error(`limits: ${JSON.stringify(answer.body)}`);
}

export function simple(extra: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    id: crypto.randomUUID(),
    kind: "generate",
    label: "simple",
    tokens_in_estimate: 1000,
    tokens_out_max: 1000,
    ...extra,
  };
}

// Every row of every table, for checks of what the store holds.
export async function dump(db: D1Database): Promise<Record<string, Record<string, unknown>[]>> {
  const out: Record<string, Record<string, unknown>[]> = {};
  for (const t of TABLES) out[t] = (await db.prepare(`select * from ${t}`).all()).results;
  return out;
}

export function todayUtc(now = new Date()): string {
  return now.toISOString().slice(0, 10);
}

// Shared by the Worker's tests: fresh local stores built from ../schema.sql,
// the two environments, and one way to make a call.
import { env } from "cloudflare:test";
import { forgetMemory } from "../src/calls";
import { type Env, handle } from "../src/index";
import schemaText from "../../schema.sql?raw";
import migrationText from "../../migrations/0002-questions.sql?raw";
import schemaV1Text from "./fixtures/schema-v1.sql?raw";
import baseLimitsFile from "../../examples/limits.json";

export const SCHEMA_SQL: string = schemaText;
// The migration from version 1 to 2, and a copy of schema.sql at version 1
// to build an old database from (fixtures/schema-v1.sql says where it is
// from).
export const MIGRATION_SQL: string = migrationText;
export const SCHEMA_V1_SQL: string = schemaV1Text;
export const BASE_LIMITS = baseLimitsFile.limits as Record<string, unknown>;

export const DEV: Env = { DB: env.DB, ENVIRONMENT: "dev", COUNT_STORE_SECRET: env.COUNT_STORE_SECRET };
export const PROD: Env = { DB: env.DB_PROD, ENVIRONMENT: "prod", COUNT_STORE_SECRET: env.PROD_SECRET };

export const TABLES = [
  "visitor_counts",
  "questions",
  "salts",
  "usage",
  "reservations",
  "limits",
  "record_figures",
  "monthly",
  "service_memory",
];

// The statements of a SQL file, comments removed. D1's exec() would split on
// lines, so each statement is prepared on its own instead.
export function statementsOf(sql: string): string[] {
  return sql
    .split("\n")
    .map((line) => line.replace(/--.*$/, ""))
    .join("\n")
    .split(";")
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
}

export function schemaStatements(): string[] {
  return statementsOf(SCHEMA_SQL);
}

export async function applySql(db: D1Database, sql: string): Promise<void> {
  await db.batch(statementsOf(sql).map((s) => db.prepare(s)));
}

export async function applySchema(db: D1Database): Promise<void> {
  await applySql(db, SCHEMA_SQL);
}

// The column a migration adds, from its `-- applies_when_missing:
// <table>.<column>` line: the same line scripts/deploy-count-store.sh reads.
export function migrationTarget(sql: string): { table: string; column: string } {
  const m = /^-- applies_when_missing: ([a-z_]+)\.([a-z_]+)$/m.exec(sql);
  if (!m) throw new Error("the migration has no applies_when_missing line");
  return { table: m[1], column: m[2] };
}

export async function hasColumn(db: D1Database, table: string, column: string): Promise<boolean> {
  const cols = await db.prepare(`select name from pragma_table_info('${table}')`).all<{ name: string }>();
  return cols.results.some((c) => c.name === column);
}

// What the deploy script does, step 1, against a local database: schema.sql,
// then the migration only if its column is missing. Returns whether the
// migration was applied.
export async function bringToCurrent(db: D1Database): Promise<boolean> {
  await applySchema(db);
  const { table, column } = migrationTarget(MIGRATION_SQL);
  if (await hasColumn(db, table, column)) return false;
  await applySql(db, MIGRATION_SQL);
  if (!(await hasColumn(db, table, column))) throw new Error(`${table}.${column} still missing`);
  return true;
}

// The shape of a database: each table's columns (name, type, not null,
// default, key position) and each index's name and table, ignoring the
// text SQLite keeps of the statements.
export async function shape(db: D1Database): Promise<unknown> {
  const objects = await db
    .prepare(
      "select type, name, tbl_name from sqlite_master where type in ('table', 'index') and name not like 'sqlite_%' and name not like '_cf_%' order by type, name",
    )
    .all<{ type: string; name: string; tbl_name: string }>();
  const out: Record<string, unknown> = {};
  for (const o of objects.results) {
    out[`${o.type} ${o.name}`] =
      o.type === "table"
        ? (await db.prepare(`select name, type, "notnull", dflt_value, pk from pragma_table_info('${o.name}') order by cid`).all()).results
        : o.tbl_name;
  }
  return out;
}

// Every table of either version dropped, so a test can build a database of
// its own choosing.
export async function emptyDatabase(db: D1Database): Promise<void> {
  await db.batch(TABLES.map((t) => db.prepare(`drop table if exists ${t}`)));
}

// Both stores emptied and rebuilt from schema.sql, and the Worker's memory of
// the day's salt forgotten, as in a fresh instance.
export async function freshStores(): Promise<void> {
  for (const db of [env.DB, env.DB_PROD]) {
    await emptyDatabase(db);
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

// A production visitor's text call of one question (S-8): 1 unit each at the
// limits of limits.json.
export function ask(visitor: string, question: string, extra: Record<string, unknown> = {}): Record<string, unknown> {
  return simple({ visitor, question, tokens_in_estimate: 100, tokens_out_max: 100, ...extra });
}

// Every row of every table, for checks of what the store holds. A table the
// database does not have (a version 1 database has no `questions`) is left
// out.
export async function dump(db: D1Database): Promise<Record<string, Record<string, unknown>[]>> {
  const present = new Set(
    (await db.prepare("select name from sqlite_master where type = 'table'").all<{ name: string }>()).results.map(
      (r) => r.name,
    ),
  );
  const out: Record<string, Record<string, unknown>[]> = {};
  for (const t of TABLES) {
    if (present.has(t)) out[t] = (await db.prepare(`select * from ${t}`).all()).results;
  }
  return out;
}

export function todayUtc(now = new Date()): string {
  return now.toISOString().slice(0, 10);
}

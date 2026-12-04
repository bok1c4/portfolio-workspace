// The calls of the count store Worker (platform design, "The count store
// Worker"; ADR-0006). Each call's effect is one D1 batch: D1 runs a batch's
// statements in order in one SQLite transaction, so a decision and the writes
// it allows cannot be split by another call (R-022, R-023, R-048).
//
// The Python fake (lib/python/portfolio_platform_fakes/count_store.py) runs
// the same statements on SQLite; keep the two in step. The shared examples in
// ../examples run against both.

import {
  absent,
  BadInput,
  bool,
  count,
  day as dayField,
  entry,
  isObj,
  type Json,
  list,
  month as monthField,
  numberOrNull,
  type Obj,
  oneOf,
  scalar,
  str,
  uuid,
  validDay,
} from "./input";

export type EnvName = "dev" | "prod";

export interface Ctx {
  db: D1Database;
  env: EnvName;
  now: Date;
  body: Obj;
  query: URLSearchParams;
}

export interface Reply {
  status: number;
  body: Obj;
}

// The value a production caller sends for work no visitor caused (R-022).
export const NOT_A_VISITOR = "NOT_A_VISITOR";

const ok = (body: Obj): Reply => ({ status: 200, body });

// ---------------------------------------------------------------------------
// Statements

// Binds exactly the parameters a statement names (?1 to ?N), so one list of
// parameters serves every statement of a batch.
function stmt(db: D1Database, sql: string, params: readonly (string | number | null)[]) {
  let n = 0;
  for (const m of sql.matchAll(/\?(\d+)/g)) n = Math.max(n, Number(m[1]));
  return db.prepare(sql).bind(...params.slice(0, n));
}

function rows<T>(result: D1Result): T[] {
  return (result.results ?? []) as T[];
}

function changes(result: D1Result): number {
  return result.meta?.changes ?? 0;
}

export function utcDay(now: Date): string {
  return now.toISOString().slice(0, 10);
}

// Units for a model and a number of tokens in and out, at the rates in the
// limits table (units per million tokens), rounded up. Null when a rate is
// missing. Computed inside the batch, so the rates in force are the ones read
// in the same transaction (R-018).
function unitsOf(model: string, tokensIn: string, tokensOut: string): string {
  return `(select cast(x as integer) + (x > cast(x as integer)) from (select
      ${tokensIn} * cast((select value from limits where name = 'rate_in.' || ${model}) as real) / 1000000.0
    + ${tokensOut} * cast((select value from limits where name = 'rate_out.' || ${model}) as real) / 1000000.0
    as x))`;
}

// ---------------------------------------------------------------------------
// The day's salt and the purge of earlier days (R-053)

// Today's salt as an HMAC key, per environment. A deployed Worker serves one
// environment; the tests run both in one runtime.
const memory = new Map<EnvName, { day: string; key: CryptoKey | null }>();

// Forgets the salt held in memory, as a fresh Worker instance would. Tests
// use it after they empty the tables.
export function forgetMemory(): void {
  memory.clear();
}

function hex(bytes: ArrayBuffer | Uint8Array): string {
  return [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function unhex(text: string): Uint8Array {
  const out = new Uint8Array(text.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(text.slice(i * 2, i * 2 + 2), 16);
  return out;
}

function previousMonthStart(now: Date): string {
  const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() - 1, 1));
  return d.toISOString().slice(0, 10);
}

// One batch: insert today's salt if absent (production only), read it back,
// and delete every salt, visitor row, question (S-8) and reservation of
// earlier days. In development also delete usage older than the previous
// month (design, "Data"). Two first callers of a day end up with the same
// salt.
async function dayBatch(ctx: Ctx): Promise<{ salt: string | null; deleted: Obj }> {
  const today = utcDay(ctx.now);
  const fresh = hex(crypto.getRandomValues(new Uint8Array(32)));
  const p = [today, fresh, previousMonthStart(ctx.now)];
  const statements = [
    ...(ctx.env === "prod"
      ? [stmt(ctx.db, "insert into salts (day, salt) values (?1, ?2) on conflict (day) do nothing", p)]
      : []),
    stmt(ctx.db, "delete from salts where day < ?1", p),
    stmt(ctx.db, "delete from visitor_counts where day < ?1", p),
    stmt(ctx.db, "delete from questions where day < ?1", p),
    stmt(ctx.db, "delete from reservations where day < ?1", p),
    ...(ctx.env === "dev"
      ? [stmt(ctx.db, "delete from usage where day < ?3", p)]
      : []),
    stmt(ctx.db, "select salt from salts where day = ?1", p),
  ];
  const results = await ctx.db.batch(statements);
  const offset = ctx.env === "prod" ? 1 : 0;
  const deleted: Obj = {
    salts: changes(results[offset]),
    visitor_counts: changes(results[offset + 1]),
    questions: changes(results[offset + 2]),
    reservations: changes(results[offset + 3]),
  };
  if (ctx.env === "dev") deleted.usage = changes(results[offset + 4]);
  const saltRow = rows<{ salt: string }>(results[results.length - 1])[0];
  return { salt: ctx.env === "prod" ? (saltRow?.salt ?? null) : null, deleted };
}

async function remember(ctx: Ctx, salt: string | null): Promise<void> {
  const key = salt
    ? await crypto.subtle.importKey("raw", unhex(salt), { name: "HMAC", hash: "SHA-256" }, false, [
        "sign",
      ])
    : null;
  memory.set(ctx.env, { day: utcDay(ctx.now), key });
}

// The HMAC key of today's salt, making the day batch first when this instance
// has none for today.
async function todaysKey(ctx: Ctx): Promise<CryptoKey | null> {
  const held = memory.get(ctx.env);
  if (held !== undefined && held.day === utcDay(ctx.now)) return held.key;
  const { salt } = await dayBatch(ctx);
  if (ctx.env === "prod" && !salt) throw new Error("no salt after the day batch");
  await remember(ctx, salt);
  return memory.get(ctx.env)!.key;
}

// HMAC-SHA256 of the address with the day's salt. The address itself is never
// written or logged (R-053).
async function visitorHash(ctx: Ctx, address: string): Promise<string> {
  const key = await todaysKey(ctx);
  if (!key) throw new Error("no salt");
  return hex(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(address)));
}

export async function purge(ctx: Ctx): Promise<Reply> {
  const { salt, deleted } = await dayBatch(ctx);
  await remember(ctx, salt);
  return ok({ day: utcDay(ctx.now), deleted });
}

// ---------------------------------------------------------------------------
// reserve (R-019, R-022, R-023, R-048, R-053, R-056)
//
// Parameters: ?1 id, ?2 day, ?3 visitor hash or null, ?4 named model or null,
// ?5 limits name of the model, ?6 Workers AI may be reserved (1/0),
// ?7 OpenRouter may be reserved (1/0), ?8 tokens in, ?9 tokens out,
// ?10 question identifier or null. ?3 and ?10 are both set (a production
// visitor's call) or both null (development, NOT_A_VISITOR, embeddings).
//
// The per-visitor limit counts questions (S-8; design, "A model call",
// "Per-visitor limit"): a visitor's call is allowed if its question already
// holds a call today and holds fewer than `visitor.calls_per_question`, or if
// the question is new today and the visitor holds fewer than `visitor.limit`
// questions. A question is keyed by day, visitor hash and identifier.

const MODEL = "coalesce(?4, (select value from limits where name = ?5))";

const DECISION = `
select
  u.units as units,
  (?6 = 1 and u.units is not null and s.wai_share is not null
     and s.wai_spent < s.wai_share and s.wai_spent + u.units <= s.wai_share) as wai_ok,
  (?7 = 1 and s.or_share is not null and s.or_spent < s.or_share) as or_ok,
  (?3 is null or (s.vlimit is not null and s.qlimit is not null and (
     (s.qcalls is not null and s.qcalls < s.qlimit)
     or (s.qcalls is null and s.vn < s.vlimit)))) as visitor_ok,
  (?3 is not null and s.qcalls is not null and s.qlimit is not null
     and s.qcalls >= s.qlimit) as question_full,
  (s.wai_share is not null and s.or_share is not null and s.vlimit is not null
     and s.qlimit is not null) as limits_set
from
  (select ${unitsOf(MODEL, "?8", "?9")} as units) as u,
  (select
     cast((select value from limits where name = 'share.workers-ai') as integer) as wai_share,
     cast((select value from limits where name = 'share.openrouter') as integer) as or_share,
     cast((select value from limits where name = 'visitor.limit') as integer) as vlimit,
     cast((select value from limits where name = 'visitor.calls_per_question') as integer) as qlimit,
     coalesce((select reserved + used from usage where day = ?2 and provider = 'workers-ai'), 0) as wai_spent,
     coalesce((select reserved + used from usage where day = ?2 and provider = 'openrouter'), 0) as or_spent,
     coalesce((select n from visitor_counts where day = ?2 and visitor_hmac = ?3), 0) as vn,
     (select calls from questions where day = ?2 and visitor_hmac = ?3 and question = ?10) as qcalls
  ) as s`;

// This batch inserted the reservation (only then is `applied` still 0).
const NEW_ROW = "exists (select 1 from reservations where id = ?1 and applied = 0)";

export const RESERVE_SQL = [
  // The reservation, inserted only if a share has room and the visitor and
  // the question are within their limits: the decision and the write are
  // one statement. When it is not inserted, no statement below writes
  // anything.
  `insert into reservations (id, day, visitor_hmac, wai_units, or_requests, applied, question)
   select ?1, ?2, ?3,
          case when d.wai_ok then d.units else 0 end,
          case when d.or_ok then 1 else 0 end,
          0, ?10
   from (${DECISION}) as d
   where (d.wai_ok or d.or_ok) and d.visitor_ok and d.limits_set
     and (?6 = 0 or d.units is not null)
     and not exists (select 1 from reservations where id = ?1)`,
  // Today's usage rows exist, if the reservation was inserted by this batch.
  `insert into usage (day, provider, reserved, used)
   select ?2, p.provider, 0, 0
   from (select 'workers-ai' as provider union all select 'openrouter') as p
   where ${NEW_ROW}
   on conflict (day, provider) do nothing`,
  // Its units and request are added to today's usage, only if it was
  // inserted by this batch.
  `update usage set reserved = reserved + (select wai_units from reservations where id = ?1 and applied = 0)
   where day = ?2 and provider = 'workers-ai' and ${NEW_ROW}`,
  `update usage set reserved = reserved + (select or_requests from reservations where id = ?1 and applied = 0)
   where day = ?2 and provider = 'openrouter' and ${NEW_ROW}`,
  // The visitor's count of questions is raised only if the reservation was
  // inserted and its question is new today. Runs before the question's row
  // is written, so "new" is read before this batch makes it exist.
  `insert into visitor_counts (day, visitor_hmac, n)
   select ?2, ?3, 1
   where ?3 is not null and ?10 is not null and ${NEW_ROW}
     and not exists (select 1 from questions where day = ?2 and visitor_hmac = ?3 and question = ?10)
   on conflict (day, visitor_hmac) do update set n = n + 1`,
  // The question holds one more call, only if the reservation was inserted.
  `insert into questions (day, visitor_hmac, question, calls)
   select ?2, ?3, ?10, 1
   where ?3 is not null and ?10 is not null and ${NEW_ROW}
   on conflict (day, visitor_hmac, question) do update set calls = calls + 1`,
  `update reservations set applied = 1 where id = ?1 and applied = 0`,
  // Read back: the row if there is one, otherwise why there is none.
  `select r.wai_units as wai_units, r.or_requests as or_requests, r.day as rday,
          d.units as units, d.wai_ok as wai_ok, d.or_ok as or_ok,
          d.visitor_ok as visitor_ok, d.question_full as question_full,
          d.limits_set as limits_set,
          (select value from limits where name = 'quota_codes') as quota_codes
   from (${DECISION}) as d left join reservations as r on r.id = ?1`,
];

interface ReserveRow {
  wai_units: number | null;
  or_requests: number | null;
  rday: string | null;
  units: number | null;
  wai_ok: number | null;
  or_ok: number | null;
  visitor_ok: number | null;
  question_full: number | null;
  limits_set: number | null;
  quota_codes: string | null;
}

// Why a call was refused, when nothing was written (design, "A model call";
// C009-14, C009-15): with no share left at any provider, `daily`, whatever
// the visitor's counts; otherwise `question` when the call's question already
// holds `visitor.calls_per_question` calls, and `visitor` when the question
// is new and the visitor already holds `visitor.limit` questions. The last
// two never both apply: a question that holds a call is never refused for
// the visitor's count, and a new question holds no call.
function refusal(row: ReserveRow): "daily" | "question" | "visitor" {
  const shareLeft = Boolean(row.wai_ok) || Boolean(row.or_ok);
  if (!shareLeft || row.visitor_ok) return "daily";
  return row.question_full ? "question" : "visitor";
}

const LABELS = ["simple", "medium", "hard"] as const;

export async function reserve(ctx: Ctx): Promise<Reply> {
  const b = ctx.body;
  const id = uuid(b, "id");
  const kind = oneOf(b, "kind", ["generate", "embed"] as const);
  const image = bool(b, "image", false);
  const tokensIn = count(b, "tokens_in_estimate");
  const tokensOut = count(b, "tokens_out_max");
  if (tokensIn + tokensOut < 1) {
    throw new BadInput("tokens_in_estimate", "tokens_in_estimate and tokens_out_max add up to 0");
  }

  let named: string | null = null;
  let limitsName: string | null = null;
  let wai = 1;
  let openrouter = 1;
  if (kind === "embed") {
    absent(b, "label", "is not taken by an embedding");
    absent(b, "model", "is not taken by an embedding");
    limitsName = "model.embed";
    openrouter = 0; // R-024: no fallback for embeddings
  } else if (b.model !== undefined) {
    absent(b, "label", "and model cannot both be given");
    if (ctx.env === "prod") {
      throw new BadInput("model", "a named model is refused in production (R-054)");
    }
    named = str(b, "model");
    if (named.startsWith("workers-ai/")) openrouter = 0;
    else if (named.startsWith("openrouter/")) wai = 0;
    else throw new BadInput("model", "model must start with workers-ai/ or openrouter/");
  } else {
    const label = oneOf(b, "label", LABELS);
    limitsName = image ? "model.image" : `model.${label}`;
    // R-055, R-019 (S-9, proposed 2026-12-04): the fallback model does not
    // read images, so a request with an image has no fallback. No OpenRouter
    // request is reserved for it, so tier `fallback` is never answered and
    // `fallback_allowed` is false; with no Workers AI share left nothing is
    // written and it is refused: daily, as an embedding is.
    if (image) openrouter = 0;
  }

  // The question (S-8): a UUID the client library makes. Its form is checked
  // wherever it is sent; an embedding never belongs to one.
  if (kind === "embed") absent(b, "question", "is not taken by an embedding");
  const sentQuestion = b.question === undefined ? null : uuid(b, "question");

  // The visitor and the question (R-022, R-053). Development ignores both;
  // embeddings skip both.
  let visitor: string | null = null;
  let question: string | null = null;
  if (ctx.env === "prod" && kind === "generate") {
    const v = b.visitor;
    if (typeof v !== "string" || v.length === 0 || v.length > 64) {
      throw new BadInput(
        "visitor",
        "a text call in production needs a visitor address or NOT_A_VISITOR",
      );
    }
    if (v === NOT_A_VISITOR) {
      if (sentQuestion !== null) {
        throw new BadInput("question", "a question needs a visitor address, not NOT_A_VISITOR");
      }
    } else {
      if (sentQuestion === null) {
        throw new BadInput("question", "a text call with a visitor address needs its question");
      }
      question = sentQuestion;
      visitor = await visitorHash(ctx, v);
    }
  }
  if (visitor === null) await todaysKey(ctx); // purge earlier days on the day's first call

  const today = utcDay(ctx.now);
  const p = [id, today, visitor, named, limitsName, wai, openrouter, tokensIn, tokensOut, question];
  const results = await ctx.db.batch(RESERVE_SQL.map((sql) => stmt(ctx.db, sql, p)));
  const row = rows<ReserveRow>(results[results.length - 1])[0];

  let quotaCodes: Json = [];
  try {
    quotaCodes = row.quota_codes ? (JSON.parse(row.quota_codes) as Json) : [];
  } catch {
    quotaCodes = [];
  }

  if (row.rday !== null) {
    const waiUnits = row.wai_units ?? 0;
    const orRequests = row.or_requests ?? 0;
    return ok({
      day: row.rday,
      tier: waiUnits > 0 ? "primary" : orRequests > 0 ? "fallback" : null,
      fallback_allowed: waiUnits > 0 && orRequests > 0,
      units_reserved: waiUnits,
      refused: null,
      quota_codes: quotaCodes,
    });
  }

  // Nothing was written. Say why.
  if (wai === 1 && row.units === null) {
    if (named !== null) throw new BadInput("model", "the store holds no rate for this model");
    throw new StoreNotReady("the store's limits are not set");
  }
  if (!row.limits_set) throw new StoreNotReady("the store's limits are not set");
  return ok({
    day: today,
    tier: null,
    fallback_allowed: false,
    units_reserved: 0,
    refused: refusal(row),
    quota_codes: quotaCodes,
  });
}

// A store that cannot answer as it should: answered 500, which the library
// treats as an unreachable store (fails closed, R-056).
export class StoreNotReady extends Error {}

// ---------------------------------------------------------------------------
// settle (R-019, R-023, R-048, R-022)
//
// Parameters: ?1 id, ?2 day, ?3 answered by Workers AI (1/0), ?4 answered by
// OpenRouter (1/0), ?5 give the call back (1/0: refused, failed or not sent),
// ?6 model, ?7 tokens in, ?8 tokens out.

const OPEN = "exists (select 1 from reservations where id = ?1 and day = ?2 and applied = 1)";
const WAI_USED = `(case when ?3 = 1
  then coalesce(${unitsOf("?6", "?7", "?8")}, (select wai_units from reservations where id = ?1))
  else 0 end)`;
// The question row of the reservation being settled (S-8). Matches nothing
// for a reservation with no question: development, NOT_A_VISITOR, an
// embedding, or a row written by the version 1 Worker.
const ITS_QUESTION = `day = (select day from reservations where id = ?1)
     and visitor_hmac = (select visitor_hmac from reservations where id = ?1)
     and question = (select question from reservations where id = ?1)`;

export const SETTLE_SQL = [
  // Workers AI: the reservation turns into what was really used.
  `update usage set
     reserved = max(0, reserved - (select wai_units from reservations where id = ?1)),
     used = used + ${WAI_USED}
   where day = ?2 and provider = 'workers-ai' and ${OPEN}`,
  // OpenRouter: the request is given back unless OpenRouter answered.
  `update usage set
     reserved = max(0, reserved - (select or_requests from reservations where id = ?1)),
     used = used + ?4
   where day = ?2 and provider = 'openrouter' and ${OPEN}`,
  // A call that was not answered gives back its place in its question
  // (S-8). First, if it is the only call the question holds, the question
  // is given back to the visitor's count: no call of it was answered,
  // since an answered call keeps its place.
  `update visitor_counts set n = n - 1
   where ?5 = 1 and n > 0 and ${OPEN}
     and day = (select day from reservations where id = ?1)
     and visitor_hmac = (select visitor_hmac from reservations where id = ?1)
     and exists (select 1 from questions where ${ITS_QUESTION} and calls <= 1)`,
  `update questions set calls = calls - 1
   where ?5 = 1 and calls > 0 and ${OPEN} and ${ITS_QUESTION}`,
  // A question left holding no call is deleted.
  `delete from questions where ?5 = 1 and calls <= 0 and ${OPEN} and ${ITS_QUESTION}`,
  `select ${OPEN} as known, ${WAI_USED} as units_used`,
  // Last: the reservation is gone, so settling twice changes nothing.
  `delete from reservations where id = ?1 and day = ?2 and applied = 1`,
];
const SETTLE_READ = SETTLE_SQL.length - 2;

export async function settle(ctx: Ctx): Promise<Reply> {
  const b = ctx.body;
  const id = uuid(b, "id");
  const outcome = oneOf(b, "outcome", ["answered", "refused", "failed", "not_sent"] as const);
  let provider: string | null = null;
  let model: string | null = null;
  let tokensIn = 0;
  let tokensOut = 0;
  if (outcome === "answered") {
    provider = oneOf(b, "provider", ["workers-ai", "openrouter"] as const);
    model = str(b, "model");
    tokensIn = count(b, "tokens_in");
    tokensOut = count(b, "tokens_out");
  }
  await todaysKey(ctx);
  const p = [
    id,
    utcDay(ctx.now),
    provider === "workers-ai" ? 1 : 0,
    provider === "openrouter" ? 1 : 0,
    outcome === "answered" ? 0 : 1,
    model,
    tokensIn,
    tokensOut,
  ];
  const results = await ctx.db.batch(SETTLE_SQL.map((sql) => stmt(ctx.db, sql, p)));
  const row = rows<{ known: number; units_used: number | null }>(results[SETTLE_READ])[0];
  return ok({ known: Boolean(row.known), units_used: row.units_used ?? 0 });
}

// ---------------------------------------------------------------------------
// limits (R-018)

// `visitor.limit` is the questions a visitor may ask in a day (S-8; 10 at
// first), `visitor.calls_per_question` the calls one question may hold (6 at
// first). The Worker holds no default for either: with no limits stored,
// `reserve` fails closed (R-056).
const WHOLE_NUMBERS = ["share.workers-ai", "share.openrouter", "visitor.limit"];
const POSITIVE_WHOLE_NUMBERS = ["visitor.calls_per_question"];
const MODEL_NAMES = ["model.simple", "model.medium", "model.hard", "model.image", "model.embed"];
const RATE = /^rate_(in|out)\.(.{1,200})$/;

export async function limits(ctx: Ctx): Promise<Reply> {
  const given = ctx.body.limits;
  if (!isObj(given)) throw new BadInput("limits", "limits must be an object of name and value");
  const stored: [string, string][] = [];
  const rated = new Set<string>();
  for (const [name, value] of Object.entries(given)) {
    const field = `limits.${name}`;
    const rate = RATE.exec(name);
    if (WHOLE_NUMBERS.includes(name)) {
      if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
        throw new BadInput(field, `${field} must be a whole number of at least 0`);
      }
      stored.push([name, String(value)]);
    } else if (POSITIVE_WHOLE_NUMBERS.includes(name)) {
      if (typeof value !== "number" || !Number.isInteger(value) || value < 1) {
        throw new BadInput(field, `${field} must be a whole number of at least 1`);
      }
      stored.push([name, String(value)]);
    } else if (MODEL_NAMES.includes(name)) {
      if (typeof value !== "string" || value.length === 0 || value.length > 200) {
        throw new BadInput(field, `${field} must be a model name`);
      }
      stored.push([name, value]);
    } else if (rate) {
      if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
        throw new BadInput(field, `${field} must be a number above 0`);
      }
      rated.add(`${rate[1]} ${rate[2]}`);
      stored.push([name, String(value)]);
    } else if (name === "quota_codes") {
      if (
        !Array.isArray(value) ||
        !value.every((c) => (typeof c === "string" && c.length > 0) || Number.isInteger(c))
      ) {
        throw new BadInput(field, `${field} must be a list of codes`);
      }
      stored.push([name, JSON.stringify(value)]);
    } else {
      throw new BadInput(field, `unknown limit ${name}`);
    }
  }
  for (const name of [...WHOLE_NUMBERS, ...POSITIVE_WHOLE_NUMBERS, ...MODEL_NAMES, "quota_codes"]) {
    if (given[name] === undefined) throw new BadInput(`limits.${name}`, `missing limit ${name}`);
  }
  for (const name of MODEL_NAMES) {
    const model = given[name] as string;
    for (const side of ["in", "out"]) {
      if (!rated.has(`${side} ${model}`)) {
        throw new BadInput(`limits.rate_${side}.${model}`, `missing rate for ${model}`);
      }
    }
  }
  for (const pair of rated) {
    const [side, model] = [pair.slice(0, pair.indexOf(" ")), pair.slice(pair.indexOf(" ") + 1)];
    const other = side === "in" ? "out" : "in";
    if (!rated.has(`${other} ${model}`)) {
      throw new BadInput(`limits.rate_${other}.${model}`, `missing rate for ${model}`);
    }
  }
  const statements = [
    ctx.db.prepare("delete from limits"),
    ...stored.map(([n, v]) => ctx.db.prepare("insert into limits (name, value) values (?1, ?2)").bind(n, v)),
  ];
  await ctx.db.batch(statements);
  return ok({ written: stored.length });
}

// ---------------------------------------------------------------------------
// usage (R-025, R-036)

interface UsageRow {
  day: string;
  provider: string;
  reserved: number;
  used: number;
}

function usageQuery(db: D1Database, kind: "day" | "month", value: string) {
  return kind === "day"
    ? db
        .prepare("select day, provider, reserved, used from usage where day = ?1 order by day, provider")
        .bind(value)
    : db
        .prepare(
          "select day, provider, reserved, used from usage where substr(day, 1, 7) = ?1 order by day, provider",
        )
        .bind(value);
}

export async function usage(ctx: Ctx): Promise<Reply> {
  const d = ctx.query.get("day");
  const m = ctx.query.get("month");
  if ((d === null) === (m === null)) throw new BadInput("day", "give exactly one of day or month");
  const q: Obj = d !== null ? { day: d } : { month: m };
  const kind = d !== null ? "day" : "month";
  const value = kind === "day" ? dayField(q, "day") : monthField(q, "month");
  const result = await usageQuery(ctx.db, kind, value).all();
  return ok({ [kind]: value, usage: rows<UsageRow>(result) as unknown as Json[] });
}

// ---------------------------------------------------------------------------
// figures, month, record (R-030; production only)

export async function figures(ctx: Ctx): Promise<Reply> {
  const m = monthField(ctx.body, "month");
  const given = list(ctx.body, "figures", 100);
  const statements = given.map((item, i) => {
    const f = entry(item, `figures.${i}`);
    const key = str(f, "key");
    const value = scalar(f, "value", `figures.${i}.value`);
    if (!validDay(f.collected_on)) {
      throw new BadInput(`figures.${i}.collected_on`, "collected_on must be a date written YYYY-MM-DD");
    }
    return ctx.db
      .prepare(
        `insert into record_figures (month, key, value, collected_on) values (?1, ?2, ?3, ?4)
         on conflict (month, key) do update set value = excluded.value, collected_on = excluded.collected_on`,
      )
      .bind(m, key, value, f.collected_on);
  });
  const results = await ctx.db.batch(statements);
  return ok({ written: results.reduce((n, r) => n + changes(r), 0) });
}

export async function month(ctx: Ctx): Promise<Reply> {
  const m = monthField({ month: ctx.query.get("month") }, "month");
  const results = await ctx.db.batch([
    ctx.db
      .prepare("select key, value, collected_on from record_figures where month = ?1 order by key")
      .bind(m),
    usageQuery(ctx.db, "month", m),
    ctx.db
      .prepare(
        "select month, provider, usd, usage, source from monthly where month < ?1 order by month, provider",
      )
      .bind(m),
    ctx.db
      .prepare(
        "select month, service, budget_mb, peak_mb from service_memory where month < ?1 order by month, service",
      )
      .bind(m),
  ]);
  return ok({
    month: m,
    figures: rows<Obj>(results[0]),
    usage: rows<Obj>(results[1]),
    records: { monthly: rows<Obj>(results[2]), service_memory: rows<Obj>(results[3]) },
  });
}

export class Conflict extends Error {}

const NOT_RECORDED = "not exists (select 1 from monthly where month = ?1)";

export async function record(ctx: Ctx): Promise<Reply> {
  const m = monthField(ctx.body, "month");
  const providers = list(ctx.body, "monthly", 20).map((item, i) => {
    const f = entry(item, `monthly.${i}`);
    return [
      str(f, "provider"),
      numberOrNull(f, "usd", `monthly.${i}.usd`),
      scalar(f, "usage", `monthly.${i}.usage`),
      str(f, "source"),
    ] as const;
  });
  if (new Set(providers.map((p) => p[0])).size !== providers.length) {
    throw new BadInput("monthly", "a provider is named twice");
  }
  const services =
    ctx.body.service_memory === undefined
      ? []
      : list(ctx.body, "service_memory", 50).map((item, i) => {
          const f = entry(item, `service_memory.${i}`);
          const budget = count(f, "budget_mb", 1_000_000);
          return [str(f, "service"), budget, numberOrNull(f, "peak_mb", `service_memory.${i}.peak_mb`)] as const;
        });
  if (new Set(services.map((s) => s[0])).size !== services.length) {
    throw new BadInput("service_memory", "a service is named twice");
  }

  // One batch, every statement guarded by "this month has no record yet". The
  // monthly rows are one statement, last, so its guard sees no row of its own.
  const values = providers.map((_, i) => `(?${2 + i * 4}, ?${3 + i * 4}, ?${4 + i * 4}, ?${5 + i * 4})`);
  const statements = [
    ...services.map(([service, budget, peak]) =>
      ctx.db
        .prepare(
          `insert into service_memory (month, service, budget_mb, peak_mb)
           select ?1, ?2, ?3, ?4 where ${NOT_RECORDED}`,
        )
        .bind(m, service, budget, peak),
    ),
    ctx.db.prepare(`delete from usage where substr(day, 1, 7) = ?1 and ${NOT_RECORDED}`).bind(m),
    ctx.db
      .prepare(
        `insert into monthly (month, provider, usd, usage, source)
         select ?1, column1, column2, column3, column4 from (values ${values.join(", ")})
         where ${NOT_RECORDED}`,
      )
      .bind(m, ...providers.flat()),
  ];
  const results = await ctx.db.batch(statements);
  const written = changes(results[results.length - 1]);
  if (written === 0) throw new Conflict(`${m} already has a record`);
  const serviceRows = results.slice(0, services.length).reduce((n, r) => n + changes(r), 0);
  return ok({ written: written + serviceRows, usage_deleted: changes(results[services.length]) });
}

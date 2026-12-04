// The count store Worker (platform design, "The count store Worker";
// ADR-0006). One per environment, bound to that environment's D1 database
// and to nothing else. A service sends it only the fixed calls below, never
// SQL. Every answer is JSON and carries `env`.
//
// Nothing of a request is logged: there is no console call in this Worker,
// and observability is off in wrangler.toml (R-053).

import * as calls from "./calls";
import type { Ctx, EnvName, Reply } from "./calls";
import { BadInput, isObj, type Obj } from "./input";

// Kept equal to the `schema_version` line of ../../schema.sql.
export const SCHEMA_VERSION = 2;

export interface Env {
  DB: D1Database;
  ENVIRONMENT: string;
  COUNT_STORE_SECRET?: string;
}

interface Call {
  method: "GET" | "POST";
  productionOnly: boolean;
  run: (ctx: Ctx) => Promise<Reply>;
}

const CALLS: Record<string, Call> = {
  reserve: { method: "POST", productionOnly: false, run: calls.reserve },
  settle: { method: "POST", productionOnly: false, run: calls.settle },
  purge: { method: "POST", productionOnly: false, run: calls.purge },
  limits: { method: "POST", productionOnly: false, run: calls.limits },
  usage: { method: "GET", productionOnly: false, run: calls.usage },
  // Monthly records live in production's store (design, "Data").
  figures: { method: "POST", productionOnly: true, run: calls.figures },
  month: { method: "GET", productionOnly: true, run: calls.month },
  record: { method: "POST", productionOnly: true, run: calls.record },
  health: {
    method: "GET",
    productionOnly: false,
    run: async () => ({ status: 200, body: { schema: SCHEMA_VERSION } }),
  },
};

function answer(env: EnvName | null, status: number, body: Obj): Response {
  return Response.json({ env, ...body }, { status });
}

// Compares the header with the secret in constant time: both are hashed to
// 32 bytes first, so neither their content nor their length shapes the time.
async function authorised(request: Request, secret: string | undefined): Promise<boolean> {
  if (!secret) return false;
  const enc = new TextEncoder();
  const [sent, wanted] = await Promise.all([
    crypto.subtle.digest("SHA-256", enc.encode(request.headers.get("Authorization") ?? "")),
    crypto.subtle.digest("SHA-256", enc.encode(`Bearer ${secret}`)),
  ]);
  return crypto.subtle.timingSafeEqual(sent, wanted);
}

export async function handle(request: Request, env: Env, now: Date): Promise<Response> {
  const name: EnvName | null =
    env.ENVIRONMENT === "dev" || env.ENVIRONMENT === "prod" ? env.ENVIRONMENT : null;
  if (name === null) return answer(null, 500, { error: "store_error", message: "environment not set" });

  // The secret is checked before anything else, the database included.
  if (!(await authorised(request, env.COUNT_STORE_SECRET))) {
    return answer(name, 401, { error: "unauthorized" });
  }

  const url = new URL(request.url);
  const match = /^\/v1\/([a-z]+)$/.exec(url.pathname);
  const call = match ? CALLS[match[1]] : undefined;
  if (!call || (call.productionOnly && name !== "prod")) {
    return answer(name, 404, { error: "not_found" });
  }
  if (request.method !== call.method) {
    return answer(name, 405, { error: "method_not_allowed", message: `use ${call.method}` });
  }

  let body: Obj = {};
  if (call.method === "POST") {
    let parsed: unknown;
    try {
      parsed = await request.json();
    } catch {
      parsed = undefined;
    }
    if (!isObj(parsed)) {
      return answer(name, 400, { error: "bad_input", field: "body", message: "the body must be a JSON object" });
    }
    body = parsed;
  }

  try {
    const reply = await call.run({ db: env.DB, env: name, now, body, query: url.searchParams });
    return answer(name, reply.status, reply.body);
  } catch (e) {
    if (e instanceof BadInput) {
      return answer(name, 400, { error: "bad_input", field: e.field, message: e.message });
    }
    if (e instanceof calls.Conflict) return answer(name, 409, { error: "conflict", message: e.message });
    if (e instanceof calls.StoreNotReady) {
      return answer(name, 500, { error: "store_error", message: e.message });
    }
    // Never the error's own text: it could carry a statement or a value.
    return answer(name, 500, { error: "store_error" });
  }
}

export default {
  fetch(request: Request, env: Env): Promise<Response> {
    return handle(request, env, new Date());
  },
} satisfies ExportedHandler<Env>;

// The shared request and answer examples of ../../examples, run against the
// Worker. The Python fake runs the same files (lib/python/tests/
// test_count_store_examples.py), so the two cannot drift apart (design,
// "Testing without Cloudflare"). Each example names the requirement it
// proves; the test title starts with it.
//
// Format of an example file:
//   requirement   R-NNN the example proves
//   about         what it shows
//   env           "dev" or "prod": which Worker answers
//   limits        optional: limits that replace those of limits.json
//                 (a null value removes one)
//   steps         calls made in order, each with
//     call        the call's name; GET for usage, month and health
//     body        the JSON body (POST), or query (GET)
//     auth        "none" or "wrong" to send no or another secret
//     repeat      how many times to send it (default 1); each send must
//                 meet expect
//     expect      status, and body: every key given must match; objects are
//                 matched by the keys given, lists element by element and in
//                 full length
// Placeholders: "$uuid" is a fresh id on every send, "$uuid:<name>" one id
// per name within an example, "$day" today's UTC date. In a limits call,
// {"$base_limits": {...}} is the limits of limits.json with those changes.
import { beforeEach, describe, expect, it } from "vitest";
import { BASE_LIMITS, call, DEV, freshStores, PROD, setLimits, todayUtc } from "./helpers";

interface Step {
  call: string;
  body?: unknown;
  query?: Record<string, string>;
  auth?: string;
  repeat?: number;
  expect: { status: number; body?: unknown };
}

interface Example {
  requirement: string;
  about: string;
  env: "dev" | "prod";
  limits?: Record<string, unknown>;
  steps: Step[];
}

const files = import.meta.glob<Example>("../../examples/*.json", { eager: true, import: "default" });

function substitute(value: unknown, ids: Map<string, string>, day: string): unknown {
  if (typeof value === "string") {
    if (value === "$uuid") return crypto.randomUUID();
    if (value.startsWith("$uuid:")) {
      if (!ids.has(value)) ids.set(value, crypto.randomUUID());
      return ids.get(value);
    }
    if (value === "$day") return day;
    return value;
  }
  if (Array.isArray(value)) return value.map((v) => substitute(v, ids, day));
  if (value !== null && typeof value === "object") {
    const obj = value as Record<string, unknown>;
    if ("$base_limits" in obj) {
      const limits: Record<string, unknown> = { ...BASE_LIMITS };
      for (const [k, v] of Object.entries(obj.$base_limits as Record<string, unknown>)) {
        if (v === null) delete limits[k];
        else limits[k] = v;
      }
      return { limits };
    }
    return Object.fromEntries(Object.entries(obj).map(([k, v]) => [k, substitute(v, ids, day)]));
  }
  return value;
}

function matches(actual: unknown, wanted: unknown, path: string): void {
  if (Array.isArray(wanted)) {
    expect(Array.isArray(actual), `${path} is a list`).toBe(true);
    const list = actual as unknown[];
    expect(list.length, `${path} length`).toBe(wanted.length);
    wanted.forEach((w, i) => matches(list[i], w, `${path}[${i}]`));
  } else if (wanted !== null && typeof wanted === "object") {
    expect(actual !== null && typeof actual === "object", `${path} is an object`).toBe(true);
    for (const [k, w] of Object.entries(wanted)) {
      expect(Object.hasOwn(actual as object, k), `${path}.${k} is present`).toBe(true);
      matches((actual as Record<string, unknown>)[k], w, `${path}.${k}`);
    }
  } else {
    expect(actual, path).toEqual(wanted);
  }
}

describe("shared examples against the Worker", () => {
  beforeEach(freshStores);

  const entries = Object.entries(files).filter(([path]) => !path.endsWith("/limits.json"));
  it("the examples folder holds examples", () => {
    expect(entries.length).toBeGreaterThan(10);
  });

  for (const [path, example] of entries) {
    const name = path.split("/").pop()!.replace(/\.json$/, "");
    it(`${example.requirement}: ${name}: ${example.about}`, async () => {
      const target = example.env === "prod" ? PROD : DEV;
      await setLimits(target, example.limits ?? {});
      const ids = new Map<string, string>();
      const day = todayUtc();
      for (const [i, step] of example.steps.entries()) {
        for (let n = 0; n < (step.repeat ?? 1); n++) {
          const answer = await call(target, step.call, {
            body: substitute(step.body, ids, day),
            query: substitute(step.query, ids, day) as Record<string, string> | undefined,
            auth: step.auth ?? "good",
          });
          const where = `step ${i + 1} (${step.call}), send ${n + 1}`;
          expect(answer.status, `${where}: ${JSON.stringify(answer.body)}`).toBe(step.expect.status);
          if (step.expect.body !== undefined) {
            matches(answer.body, substitute(step.expect.body, ids, day), where);
          }
        }
      }
    });
  }
});

// A throwaway Worker for one measurement (design task T-02, first step;
// ADR-0006): how long one call to a Worker in front of D1 takes. It is
// deployed by the `confirm` workflow, called 20 times, and deleted by the
// same run. It is not the count store Worker; that is built in T-11.
//
// Three calls, each refused without the secret made inside the job:
//   GET  /health  no database
//   POST /setup   create the scratch table and start its counter at 0
//   POST /add     the conditional add in one statement (R-022)
//   POST /drop    remove the scratch table

function same(a, b) {
  // Constant-time comparison of two strings of equal length.
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

export default {
  async fetch(request, env) {
    const sent = request.headers.get("Authorization") || "";
    if (!env.MEASURE_SECRET || !same(sent, `Bearer ${env.MEASURE_SECRET}`)) {
      return Response.json({ error: "unauthorized" }, { status: 401 });
    }
    const path = new URL(request.url).pathname;
    if (request.method === "GET" && path === "/health") {
      return Response.json({ ok: true });
    }
    if (request.method !== "POST") {
      return Response.json({ error: "not found" }, { status: 404 });
    }
    if (path === "/setup") {
      await env.DB.batch([
        env.DB.prepare(
          "create table if not exists measure_scratch (k text primary key, n integer not null)",
        ),
        env.DB.prepare(
          "insert into measure_scratch (k, n) values ('c', 0) on conflict (k) do update set n = 0",
        ),
      ]);
      return Response.json({ ok: true });
    }
    if (path === "/add") {
      const started = Date.now();
      const row = await env.DB.prepare(
        "update measure_scratch set n = n + 1 where k = 'c' and n < ?1 returning n",
      )
        .bind(1000000)
        .first();
      return Response.json({ n: row ? row.n : null, d1_ms: Date.now() - started });
    }
    if (path === "/drop") {
      await env.DB.exec("drop table if exists measure_scratch");
      return Response.json({ ok: true });
    }
    return Response.json({ error: "not found" }, { status: 404 });
  },
};

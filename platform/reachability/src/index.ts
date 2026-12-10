// The reachability Worker: a 15-minute cron trigger that runs the check, and
// one read address for the monthly record (design-stage-2.md, "Addition:
// reachability from a Cloudflare Worker"; R-075).
import { EmailMessage } from "cloudflare:email";
import { type Deps, monthCounts, runCheck } from "./check";

export interface Env {
  DB: D1Database;
  MAILER: SendEmail;
  HEALTH_URL: string;
  SENDER: string;
  ALERTS: string;
  ALERT_TO?: string; // the owner's address, a secret (R-082)
}

function rawMail(from: string, to: string, subject: string, body: string, date: Date): string {
  return [
    `From: Reachability <${from}>`,
    `To: ${to}`,
    `Subject: ${subject}`,
    `Date: ${date.toUTCString()}`,
    `Message-ID: <${crypto.randomUUID()}@bok1c4.com>`,
    "MIME-Version: 1.0",
    "Content-Type: text/plain; charset=utf-8",
    "",
    body,
  ].join("\r\n");
}

export function depsFrom(env: Env): Deps {
  return {
    db: env.DB,
    healthUrl: env.HEALTH_URL,
    // No address set means nothing can be sent, so no mail is tried.
    alerts: env.ALERTS === "on" && !!env.ALERT_TO,
    fetch: (url, init) => fetch(url, init),
    now: () => new Date(),
    send: async (subject, body) => {
      const to = env.ALERT_TO as string;
      await env.MAILER.send(new EmailMessage(env.SENDER, to, rawMail(env.SENDER, to, subject, body, new Date())));
    },
  };
}

export async function handleFetch(req: Request, env: Env): Promise<Response> {
  const url = new URL(req.url);
  if (req.method === "GET" && url.pathname === "/month") {
    const counts = await monthCounts(env.DB, url.searchParams.get("m") ?? "");
    if (!counts) return Response.json({ error: "m must be YYYY-MM" }, { status: 400 });
    // Read-only, counts only, cached for 5 minutes, so it cannot be used to
    // load the database.
    return Response.json(counts, { headers: { "Cache-Control": "public, max-age=300" } });
  }
  return new Response("not found", { status: 404 });
}

export default {
  // The run lasts until the check is recorded; nothing waits on a timer.
  async scheduled(_c: ScheduledController, env: Env): Promise<void> {
    await runCheck(depsFrom(env));
  },
  fetch: handleFetch,
} satisfies ExportedHandler<Env>;

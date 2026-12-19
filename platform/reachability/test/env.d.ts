// Bindings the tests see: the Worker's own, from wrangler.toml.
declare namespace Cloudflare {
  interface Env {
    DB: D1Database;
    HEALTH_URL: string;
    SENDER: string;
    ALERTS: string;
  }
}

declare module "*.sql?raw" {
  const text: string;
  export default text;
}

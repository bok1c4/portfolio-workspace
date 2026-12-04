// Bindings the tests see (vitest.config.ts): the development Worker's own
// from wrangler.toml, plus a second local database and secret standing in for
// production's. All values are fake.
declare namespace Cloudflare {
  interface Env {
    DB: D1Database;
    DB_PROD: D1Database;
    ENVIRONMENT: string;
    COUNT_STORE_SECRET: string;
    PROD_SECRET: string;
  }
}

declare module "*.sql?raw" {
  const text: string;
  export default text;
}

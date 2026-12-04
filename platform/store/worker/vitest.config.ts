// The Worker's tests run inside Cloudflare's local runtime (workerd) with a
// local D1 from Miniflare (design, "Testing without Cloudflare"). Nothing
// here reaches a Cloudflare account: remote bindings are off and the
// secrets are fake test values.
import { cloudflareTest } from "@cloudflare/vitest-plugin";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [
    cloudflareTest({
      remoteBindings: false,
      wrangler: { configPath: "./wrangler.toml", environment: "dev" },
      miniflare: {
        // A second local database stands in for production's, so the tests
        // can show the two stores apart (R-025).
        d1Databases: ["DB_PROD"],
        bindings: {
          COUNT_STORE_SECRET: "fake-dev-secret-for-tests",
          PROD_SECRET: "fake-prod-secret-for-tests",
        },
      },
    }),
  ],
  test: {
    include: ["test/**/*.test.ts"],
  },
});

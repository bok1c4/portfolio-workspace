// The Worker's tests run in Cloudflare's local runtime (workerd) with a
// local D1 from Miniflare. Nothing here reaches a Cloudflare account, the
// health address or a mail server: the check gets fakes for all three.
import { cloudflareTest } from "@cloudflare/vitest-plugin";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [
    cloudflareTest({
      remoteBindings: false,
      wrangler: { configPath: "./wrangler.toml" },
    }),
  ],
  test: {
    include: ["test/**/*.test.ts"],
  },
});

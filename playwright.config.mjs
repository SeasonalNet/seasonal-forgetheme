import { defineConfig } from "@playwright/test";

const base = `http://127.0.0.1:3218${process.env.FORGEJO_SUB_URL || ""}`;
export default defineConfig({
  testDir: "./tests/browser",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: "list",
  outputDir: ".artifacts/test-results",
  use: {
    baseURL: base + "/",
    browserName: "chromium",
    launchOptions: { chromiumSandbox: false },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "node tools/fixture.mjs",
    url: base + "/assets/sf-fixture-ready.txt",
    reuseExistingServer: false,
    gracefulShutdown: { signal: "SIGTERM", timeout: 5000 },
    timeout: 120000,
  },
});

import { defineConfig, devices } from "@playwright/test";

// `pnpm e2e` builds nothing: run `pnpm build` first. E2E_BASE_URL points the same tests at a deployed site.
const live = process.env.E2E_BASE_URL;

export default defineConfig({
  testDir: "./e2e",
  testMatch: "*.e2e.ts", // not *.test.ts or *.spec.ts: those belong to vitest
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0, // a page about flaky tests does not get to retry its own
  reporter: "list",
  timeout: 150_000,
  use: { baseURL: live ?? "http://localhost:3211", trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: live
    ? undefined
    : { command: "pnpm start --port 3211", url: "http://localhost:3211", reuseExistingServer: false },
});

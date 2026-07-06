import { defineConfig, devices } from "@playwright/test";

/**
 * E2E against the real app: `reflex run` (web) + tests/e2e/_fake_worker.py
 * (deterministic activities on the real Temporal task queue). The dev stack
 * (SurrealDB, Temporal, SearxNG) must be up: deploy/docker-compose.dev.yml.
 */
export default defineConfig({
  testDir: "tests/e2e",
  timeout: 60_000,
  fullyParallel: false, // flows share the sovereign record; keep ordering simple
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],
  outputDir: ".web/test-results",
  use: {
    baseURL: "http://localhost:3000",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1280, height: 800 } } },
    { name: "mobile", use: { ...devices["Desktop Chrome"], viewport: { width: 375, height: 720 } } },
  ],
  webServer: {
    command: "uv run reflex run",
    url: "http://localhost:3000",
    reuseExistingServer: true,
    timeout: 240_000,
  },
  globalSetup: "./tests/e2e/global-setup.ts",
});

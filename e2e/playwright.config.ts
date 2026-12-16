import { defineConfig, devices } from "@playwright/test";

import { API_URL, WEB_URL } from "./env";

// The E2E suite starts its own backend and frontend on separate ports, with the mock LLM,
// so results never depend on Gemini or on whatever you have running on 3000 and 8000.

export default defineConfig({
  testDir: "./tests",
  // All tests share one backend and one database, so they run one at a time.
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: WEB_URL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      name: "backend",
      command: "uv run uvicorn app.api.main:app --port 8100",
      cwd: "../backend",
      url: `${API_URL}/health`,
      env: {
        LLM_PROVIDER: "mock",
        DATABASE_URL: "sqlite:///./e2e.db",
        CORS_ORIGINS: WEB_URL,
      },
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      name: "frontend",
      command: "npm run build && npx next start --port 3100",
      cwd: "../frontend",
      url: WEB_URL,
      env: { NEXT_PUBLIC_API_URL: API_URL },
      reuseExistingServer: false,
      timeout: 240_000,
    },
  ],
});

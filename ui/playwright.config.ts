import { defineConfig } from "@playwright/test";

const UI_URL = `http://localhost:${process.env.KALAM_UI_PORT ?? "3550"}`;
const API_URL = `http://127.0.0.1:${process.env.KALAM_API_PORT ?? "3551"}`;
const SERVER_TIMEOUT_MS = 120_000;

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  timeout: 90_000,
  expect: { timeout: 20_000 },
  use: {
    baseURL: UI_URL,
    channel: "chrome",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      name: "api",
      command: "uv run kalam api",
      cwd: "..",
      url: `${API_URL}/stats`,
      timeout: SERVER_TIMEOUT_MS,
      reuseExistingServer: true,
    },
    {
      name: "ui",
      command: "bun run dev",
      url: UI_URL,
      timeout: SERVER_TIMEOUT_MS,
      reuseExistingServer: true,
    },
  ],
});

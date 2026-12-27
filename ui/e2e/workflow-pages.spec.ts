import { expect, test, type Page } from "@playwright/test";

const NAME = "e2e-smoke";
const TEXT = "ازاي نبدأ مشروع جديد من الصفر";
const DEFINITION = {
  name: NAME,
  title: "E2E smoke",
  description: "Coverage and direction only, no model call.",
  inputs: [
    { name: "english", label: "Text to check", type: "text" },
    { name: "destination", label: "Destination", type: "choice", options: ["doc", "teleprompter"], default: "teleprompter" },
  ],
  result: "final",
  steps: [
    { id: "cover", kind: "corpus_cover", text: "english" },
    { id: "final", kind: "direction", text: "english", destination: "destination" },
  ],
};

async function openWorkflow(page: Page) {
  await page.goto("/workflows");
  await page.getByPlaceholder("Find a workflow").fill("E2E smoke");
  await page.getByRole("link", { name: /E2E smoke/ }).click();
  await expect(page).toHaveURL(`/workflows/${NAME}`);
}

test.describe.configure({ mode: "serial" });

test.beforeAll(async ({ request }) => {
  const saved = await request.put(`/backend/workflows/${NAME}`, { data: DEFINITION });
  expect(saved.ok()).toBe(true);
});

test.afterAll(async ({ request }) => {
  await request.delete(`/backend/workflows/${NAME}`);
});

test("running a workflow streams its steps and shows the result", async ({ page }) => {
  await openWorkflow(page);
  await page.getByLabel("Text to check").fill(TEXT);
  await page.getByRole("button", { name: "Run" }).click();

  await expect(page).toHaveURL(new RegExp(`/workflows/${NAME}/runs/`));
  await expect(page.getByText("cover", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("final", { exact: true }).first()).toBeVisible();
  await expect(page.getByTestId("workflow-result")).toHaveText(TEXT);
  await expect(page.getByText("Done")).toBeVisible();
});

test("finished runs are listed on the workflow and can be opened again", async ({ page }) => {
  await openWorkflow(page);
  await page.getByRole("tab", { name: "Runs" }).click();
  await page.getByRole("link", { name: TEXT }).first().click();
  await expect(page.getByTestId("workflow-result")).toHaveText(TEXT);
});

test("the visual editor adds a step and saves", async ({ page }) => {
  await openWorkflow(page);
  await page.getByRole("tab", { name: "Edit" }).click();
  await page.getByRole("button", { name: "Word coverage" }).click();
  await expect(page.getByRole("button", { name: "Remove cover_2" })).toBeVisible();
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByText(/Saved\. The next run/)).toBeVisible();
});

test("steps can be reordered with the keyboard on their drag handle", async ({ page }) => {
  await openWorkflow(page);
  await page.getByRole("tab", { name: "Edit" }).click();
  const names = page.locator("ol li button.flex-1");
  await expect(names.first()).toContainText("cover");

  await page.getByRole("button", { name: "Drag cover_2" }).focus();
  await page.keyboard.press("Space");
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("Space");

  await expect(names.first()).toContainText("cover_2");
});

test("the JSON editor saves a valid definition and refuses a broken one", async ({ page }) => {
  await openWorkflow(page);
  await page.getByRole("tab", { name: "Edit" }).click();
  await page.getByRole("button", { name: "JSON", exact: true }).click();

  const editor = page.getByLabel("Workflow definition (JSON)");
  await editor.fill(JSON.stringify({ ...DEFINITION, result: "ghost" }));
  await page.getByRole("button", { name: "Save JSON" }).click();
  await expect(page.getByText(/never produced/)).toBeVisible();

  await editor.fill(JSON.stringify({ ...DEFINITION, title: "E2E smoke edited" }));
  await page.getByRole("button", { name: "Save JSON" }).click();
  await expect(page.getByText(/Saved\. The next run/)).toBeVisible();
});

test("the translate page takes English text and starts a translation", async ({ page }) => {
  await page.goto("/translate");
  await expect(page).toHaveURL("/translate");
  const button = page.getByRole("button", { name: "Translate", exact: true });
  await expect(button).toBeDisabled();
  await page.getByLabel("English text").fill("A load balancer spreads requests across several servers.");
  await expect(button).toBeEnabled();
  const started = page.waitForResponse((response) => response.url().endsWith("/translate") && response.status() === 202);
  await button.click();
  await started;
  await expect(page.getByText(/Translating|Writing the final version/).or(page.locator("[dir=rtl]")).first()).toBeVisible();
});

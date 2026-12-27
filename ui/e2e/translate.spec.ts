import { expect, test } from "@playwright/test";

test("click a word, type a replacement, and the change is logged then removed", async ({ page, request }) => {
  await page.goto("/translate");
  await page.getByLabel("English text").fill("A load balancer spreads requests across several servers.");
  await page.getByRole("button", { name: "Translate", exact: true }).click();

  const result = page.locator("p[dir=rtl]");
  await expect(result).toBeVisible({ timeout: 180_000 });
  await result.locator("[data-slot=popover-trigger]").first().click();
  await expect(page.getByText("Other ways to say it")).toBeVisible();

  const logged = page.waitForResponse((response) => response.url().endsWith("/translate/edits") && response.status() === 201);
  await page.getByPlaceholder("Type your own").fill("كلمة_اختبار");
  await page.getByRole("button", { name: "Use" }).click();
  const edit = (await (await logged).json()) as { id: string; to_word: string; context: string };

  expect(edit.to_word).toBe("كلمة_اختبار");
  expect(edit.context.length).toBeGreaterThan(0);
  await expect(page.getByText("1 change logged.")).toBeVisible();
  await expect(result).toContainText("كلمة_اختبار");

  await page.getByRole("tab", { name: "History" }).click();
  await expect(page.getByText("A load balancer spreads requests across several servers.").first()).toBeVisible();

  expect((await request.delete(`/backend/translate/edits/${edit.id}`)).status()).toBe(204);
  const jobId = (await (await request.get(`/backend/translations?limit=1`)).json())[0].id as string;
  expect((await request.delete(`/backend/translations/${jobId}`)).status()).toBe(204);
});

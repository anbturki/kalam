import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

const STAMP = Date.now().toString(36);
const TITLE = `e2e own file ${STAMP}`;
const SENTENCE = `هذا اختبار شامل لنظام كلام رقم ${STAMP} عن القهوة الباردة في ليلة شتوية`;
const SRT = `1\n00:00:01,000 --> 00:00:05,000\n${SENTENCE}\n\n2\n00:00:05,500 --> 00:00:09,000\nوالمشروع الجديد يبدأ من فنجان واحد\n`;
const NETWORK = process.env.KALAM_E2E_NETWORK === "1";
const LINK = process.env.KALAM_E2E_LINK ?? "https://www.youtube.com/watch?v=tMxFTbZ3o0U";
const JOB_DONE_TIMEOUT_MS = 60_000;

let importedId: string | null = null;

async function findImportedId(request: APIRequestContext): Promise<string | null> {
  const videos = (await (await request.get("/backend/videos")).json()) as { video_id: string; title: string }[];
  return videos.find((video) => video.title === TITLE)?.video_id ?? null;
}

async function removeIfPresent(request: APIRequestContext, videoId: string | null) {
  if (videoId) await request.delete(`/backend/videos/${encodeURIComponent(videoId)}`);
}

async function importCaptions(page: Page) {
  await page.goto("/add");
  await page.getByRole("tab", { name: "Files" }).click();
  await page.getByLabel(/Caption files/).setInputFiles({
    name: "e2e-captions.srt",
    mimeType: "application/x-subrip",
    buffer: Buffer.from(SRT),
  });
  await page.getByLabel(/^Title/).fill(TITLE);
  await page.getByRole("button", { name: /^Import/ }).click();
}

test.describe.configure({ mode: "serial" });

test.afterAll(async ({ request }) => {
  await removeIfPresent(request, importedId ?? (await findImportedId(request)));
});

test("tools are healthy", async ({ page }) => {
  await page.goto("/add");
  for (const tool of ["yt-dlp", "deno", "ffmpeg"]) {
    await expect(page.getByText(tool, { exact: true })).toBeVisible();
  }
  await expect(page.locator("svg.text-destructive")).toHaveCount(0);
});

test("importing a caption file stores, indexes and embeds it", async ({ page, request }) => {
  await importCaptions(page);

  await expect(page.getByText("Done")).toBeVisible({ timeout: JOB_DONE_TIMEOUT_MS });
  await expect(page.getByText(TITLE)).toBeVisible();
  await expect(page.getByText(/Indexed \d+ transcripts/)).toBeVisible();
  await expect(page.getByText(/Embedded \d+ new chunks/)).toBeVisible();
  importedId = await findImportedId(request);
  expect(importedId).not.toBeNull();
});

test("search finds the imported file from an English query", async ({ page }) => {
  await page.goto("/search");
  await page.getByPlaceholder(/procrastinating/).fill("cold coffee on a winter night, a new project starts with one cup");
  await page.getByRole("button", { name: "Search" }).click();

  const results = page.locator("section article");
  await expect(results.first().getByRole("link", { name: TITLE }).first()).toBeVisible();
  await expect(results.first().getByText("YouTube")).toHaveCount(0);
});

test("similar passages load from a result", async ({ page }) => {
  await page.goto("/search");
  await page.getByPlaceholder(/procrastinating/).fill("cold coffee on a winter night, a new project starts with one cup");
  await page.getByRole("button", { name: "Search" }).click();
  await page.getByRole("button", { name: "Similar" }).first().click();

  await expect(page.getByRole("heading", { name: new RegExp(`Similar to ${TITLE}`) })).toBeVisible();
  await expect(page.locator("section article").first()).toBeVisible();
});

test("transcript shows the cues and exports as srt and markdown", async ({ page, request }) => {
  await page.goto(`/videos/${importedId}`);
  await expect(page.getByRole("heading", { name: TITLE })).toBeVisible();
  await expect(page.getByText(SENTENCE)).toBeVisible();
  await expect(page.getByText("YouTube", { exact: true })).toHaveCount(0);

  const srt = await request.get(`/backend/videos/${importedId}/export?format=srt`);
  expect(await srt.text()).toContain("00:00:01,000 --> 00:00:05,000");
  const markdown = await request.get(`/backend/videos/${importedId}/export?format=md`);
  expect(await markdown.text()).toContain(`# ${TITLE}`);
});

test("library lists the video and removes it", async ({ page, request }) => {
  await page.goto("/library");
  const card = page.locator("article").filter({ hasText: TITLE });
  await expect(card).toBeVisible();

  await card.getByRole("button", { name: "Remove video" }).click();
  await card.getByRole("button", { name: "Remove", exact: true }).click();

  await expect(page.locator("article").filter({ hasText: TITLE })).toHaveCount(0);
  expect(await findImportedId(request)).toBeNull();
});

test("eval scores a search mode", async ({ page }) => {
  await page.goto("/eval");
  await page.getByRole("button", { name: "Run" }).click();

  await expect(page.getByText(/over 24 queries/)).toBeVisible({ timeout: JOB_DONE_TIMEOUT_MS });
  await expect(page.getByRole("cell", { name: "all", exact: true })).toBeVisible();
});

test.describe("needs the network", () => {
  test.skip(!NETWORK, "set KALAM_E2E_NETWORK=1 to run YouTube sync");

  test("syncing a link adds the video through the whole pipeline", async ({ page, request }) => {
    const linkedId = new URL(LINK).searchParams.get("v");
    const before = (await (await request.get("/backend/videos")).json()) as { video_id: string }[];
    const existed = before.some((video) => video.video_id === linkedId);

    try {
      await page.goto("/add");
      await page.getByPlaceholder(/youtube/).fill(LINK);
      await page.getByRole("button", { name: /^Sync/ }).click();

      await expect(page.getByText("Done")).toBeVisible({ timeout: 3 * JOB_DONE_TIMEOUT_MS });
      await expect(page.getByText(/Indexed \d+ transcripts/)).toBeVisible();
      const after = (await (await request.get("/backend/videos")).json()) as { video_id: string }[];
      expect(after.some((video) => video.video_id === linkedId)).toBe(true);
    } finally {
      if (!existed) await removeIfPresent(request, linkedId);
    }
  });
});

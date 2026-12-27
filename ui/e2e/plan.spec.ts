import { expect, test, type APIRequestContext } from "@playwright/test";

const TITLE = "E2E plan series";

type Created = { id: string };

async function post(request: APIRequestContext, path: string, data: object): Promise<Created> {
  const response = await request.post(`/backend${path}`, { data });
  expect(response.ok()).toBe(true);
  return (await response.json()) as Created;
}

let seriesId = "";

test.describe.configure({ mode: "serial" });

test.beforeAll(async ({ request }) => {
  seriesId = (await post(request, "/plan/series", { title: TITLE })).id;
  const playlist = await post(request, `/plan/series/${seriesId}/playlists`, { name: "Basics" });
  await post(request, `/plan/playlists/${playlist.id}/episodes`, { title: "First episode" });
  await post(request, `/plan/playlists/${playlist.id}/episodes`, { title: "Second episode" });
});

test.afterAll(async ({ request }) => {
  await request.delete(`/backend/plan/series/${seriesId}`);
});

test("the series is listed and opens with its playlists and episodes", async ({ page }) => {
  await page.goto("/plan");
  await page.getByRole("link", { name: new RegExp(TITLE) }).click();
  await expect(page).toHaveURL(`/plan/${seriesId}`);
  await expect(page.getByRole("button", { name: "First episode", exact: true })).toBeVisible();
  await expect(page.getByText("Idea 2")).toBeVisible();
});

test("changing an episode status updates the progress and is kept", async ({ page }) => {
  await page.goto(`/plan/${seriesId}`);
  await page.getByRole("combobox", { name: "Status" }).first().click();
  const saved = page.waitForResponse((response) => response.request().method() === "PATCH" && response.url().includes("/plan/episodes/"));
  await page.getByRole("option", { name: "Published" }).click();
  await expect(page.getByText("Published 1")).toBeVisible();
  await saved;

  await page.reload();
  await expect(page.getByText("Published 1")).toBeVisible();
});

test("an episode is edited in the side sheet", async ({ page }) => {
  await page.goto(`/plan/${seriesId}`);
  await page.getByRole("button", { name: "Second episode", exact: true }).click();
  await page.getByLabel("Title", { exact: true }).fill("Second episode, renamed");
  await page.getByLabel("The problem on the board").fill("A shop's server falls over");
  const saved = page.waitForResponse((response) => response.request().method() === "PATCH" && response.url().includes("/plan/episodes/"));
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("button", { name: "Second episode, renamed", exact: true })).toBeVisible();
  await saved;
});

test("episodes can be reordered with the keyboard", async ({ page }) => {
  await page.goto(`/plan/${seriesId}`);
  const titles = page.locator("ol li button.flex-1");
  await expect(titles.first()).toHaveText("First episode");

  await page.getByRole("button", { name: "Drag Second episode, renamed" }).focus();
  await page.keyboard.press("Space");
  await page.keyboard.press("ArrowUp");
  const ordered = page.waitForResponse((response) => response.url().includes("/episode-order"));
  await page.keyboard.press("Space");

  await expect(titles.first()).toHaveText("Second episode, renamed");
  await ordered;
  await page.reload();
  await expect(titles.first()).toHaveText("Second episode, renamed");
});

test("a new episode and a new playlist can be added", async ({ page }) => {
  await page.goto(`/plan/${seriesId}`);
  await page.getByLabel("New episode in Basics").fill("Third episode");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByRole("button", { name: "Third episode", exact: true })).toBeVisible();

  await page.getByLabel("New playlist name").fill("Security");
  await page.getByRole("button", { name: "Add playlist" }).click();
  await expect(page.getByText("Security").first()).toBeVisible();
});

test("a link with custom fields is attached to an episode and removed again", async ({ page }) => {
  await page.goto(`/plan/${seriesId}`);
  await page.getByRole("button", { name: "First episode", exact: true }).click();

  await page.getByLabel("Resource title").fill("IAM docs");
  await page.getByLabel("Resource link").fill("https://docs.aws.amazon.com/iam");
  await page.getByRole("button", { name: "Add field" }).click();
  await page.getByLabel("Data key 1").fill("pages");
  await page.getByLabel("Data value 1").fill("12");
  const saved = page.waitForResponse((response) => response.request().method() === "POST" && response.url().includes("/resources"));
  await page.getByRole("button", { name: "Add resource" }).click();
  await saved;

  await expect(page.getByText("pages: 12")).toBeVisible();
  await expect(page.getByRole("link", { name: "Open IAM docs" })).toHaveAttribute("href", "https://docs.aws.amazon.com/iam");

  const removed = page.waitForResponse((response) => response.request().method() === "DELETE" && response.url().includes("/resources/"));
  await page.getByRole("button", { name: "Remove IAM docs" }).click();
  await removed;
  await expect(page.getByText("Nothing attached yet.")).toBeVisible();
});

test("a passage from my transcripts can be attached to an episode", async ({ page }) => {
  await page.goto(`/plan/${seriesId}`);
  await page.getByRole("button", { name: "First episode", exact: true }).click();

  await page.getByLabel("Find in my transcripts").fill("ازاي نبدأ مشروع جديد");
  await page.getByRole("button", { name: "Find", exact: true }).click();
  const saved = page.waitForResponse((response) => response.request().method() === "POST" && response.url().includes("/resources"));
  await page.getByRole("button", { name: "Attach" }).first().click();
  await saved;

  await expect(page.getByText("transcript", { exact: true }).first()).toBeVisible();
});

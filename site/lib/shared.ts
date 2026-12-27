import { createGetUrl } from "fumadocs-core/source";

export const appName = "Kalam";
export const docsRoute = "/docs";
export const docsImageRoute = "/og/docs";

export const gitConfig = {
  user: "anbturki",
  repo: "kalam",
  branch: "main",
};

export const basePath = process.env.NEXT_PUBLIC_DOCS_BASE_PATH ?? "";

const getImageUrl = createGetUrl(docsImageRoute);

export function getPageImageUrl(page: { slugs: string[]; locale?: string }) {
  const segments = [...page.slugs, "image.png"];

  return { segments, url: getImageUrl(segments, page.locale) };
}

export const repositoryUrl = `https://github.com/${gitConfig.user}/${gitConfig.repo}`;

export const installCommand = `uvx --from git+${repositoryUrl} kalam setup`;

import type { BaseLayoutProps } from "fumadocs-ui/layouts/shared";
import { BrandMark } from "@/components/brand-mark";
import { appName, repositoryUrl } from "./shared";

export function baseOptions(): BaseLayoutProps {
  return {
    nav: {
      title: (
        <>
          <BrandMark />
          <span className="text-lg font-semibold">{appName}</span>
        </>
      ),
    },
    githubUrl: repositoryUrl,
  };
}

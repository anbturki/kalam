import { HomeLayout } from "fumadocs-ui/layouts/home";
import { baseOptions } from "@/lib/layout.shared";

const LINKS = [
  { text: "Docs", url: "/docs" },
  { text: "Configuration", url: "/docs/configuration" },
  { text: "MCP", url: "/docs/mcp" },
];

export default function Layout({ children }: LayoutProps<"/">) {
  return (
    <HomeLayout {...baseOptions()} links={LINKS}>
      {children}
    </HomeLayout>
  );
}

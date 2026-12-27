"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { CalendarRange, CirclePlus, FlaskConical, Languages, LayoutDashboard, LibraryBig, ListChecks, ScrollText, Search, Workflow, type LucideIcon } from "lucide-react";
import { Suspense, type CSSProperties, type ReactNode } from "react";

import { CorpusStats } from "@/components/layout/corpus-stats";
import { Separator } from "@/components/ui/separator";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarRail,
  SidebarTrigger,
} from "@/components/ui/sidebar";

const SIDEBAR_STYLE = { "--sidebar-width": "12.5rem", "--sidebar-width-icon": "3rem" } as CSSProperties;

type NavItem = { href: string; label: string; icon: LucideIcon };
type NavGroup = { label: string; items: readonly NavItem[] };

const NAV: readonly NavGroup[] = [
  {
    label: "Explore",
    items: [
      { href: "/", label: "Overview", icon: LayoutDashboard },
      { href: "/search", label: "Search", icon: Search },
      { href: "/library", label: "Library", icon: LibraryBig },
    ],
  },
  {
    label: "Bring in",
    items: [
      { href: "/add", label: "Add videos", icon: CirclePlus },
      { href: "/jobs", label: "Jobs", icon: ListChecks },
    ],
  },
  {
    label: "Create",
    items: [
      { href: "/plan", label: "Plan", icon: CalendarRange },
      { href: "/teleprompter", label: "Teleprompter", icon: ScrollText },
      { href: "/translate", label: "Translate", icon: Languages },
      { href: "/workflows", label: "Workflows", icon: Workflow },
    ],
  },
  { label: "Quality", items: [{ href: "/eval", label: "Evaluate search", icon: FlaskConical }] },
];

const ALL_ITEMS = NAV.flatMap((group) => group.items);

function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname.startsWith(href);
}

function NavGroups({ pathname }: { pathname: string }) {
  return (
    <>
      {NAV.map((group) => (
        <SidebarGroup key={group.label}>
          <SidebarGroupLabel>{group.label}</SidebarGroupLabel>
          <SidebarMenu>
            {group.items.map(({ href, label, icon: Icon }) => (
              <SidebarMenuItem key={href}>
                <SidebarMenuButton isActive={isActive(pathname, href)} tooltip={label} render={<Link href={href} />}>
                  <Icon />
                  <span>{label}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            ))}
          </SidebarMenu>
        </SidebarGroup>
      ))}
    </>
  );
}

function ActiveNav() {
  return <NavGroups pathname={usePathname()} />;
}

function CurrentTitle() {
  const pathname = usePathname();
  const current = ALL_ITEMS.find((item) => isActive(pathname, item.href));
  return <span className="text-sm font-medium">{current?.label ?? "Video"}</span>;
}

export function FullBleed({ children }: { children: ReactNode }) {
  return (
    <div data-full-bleed className="flex min-h-0 flex-1 flex-col md:flex-row">
      {children}
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <SidebarProvider style={SIDEBAR_STYLE} className="h-full">
      <Sidebar collapsible="icon">
        <SidebarHeader>
          <Link href="/" className="flex items-center gap-2 px-1 py-0.5">
            <span className="flex size-7 shrink-0 items-center justify-center rounded-md bg-primary text-base font-semibold text-primary-foreground">
              ك
            </span>
            <span className="text-sm font-semibold tracking-tight group-data-[collapsible=icon]:hidden">kalam</span>
          </Link>
        </SidebarHeader>
        <SidebarContent>
          <Suspense fallback={<NavGroups pathname="" />}>
            <ActiveNav />
          </Suspense>
        </SidebarContent>
        <SidebarFooter className="group-data-[collapsible=icon]:hidden">
          <CorpusStats />
        </SidebarFooter>
        <SidebarRail />
      </Sidebar>
      <SidebarInset className="min-h-0 overflow-hidden">
        <header className="flex h-12 shrink-0 items-center gap-2 border-b px-4">
          <SidebarTrigger />
          <Separator orientation="vertical" className="h-4" />
          <Suspense fallback={null}>
            <CurrentTitle />
          </Suspense>
        </header>
        <main className="flex min-h-0 flex-1 flex-col overflow-auto">
          <div className="mx-auto flex min-h-full w-full max-w-5xl flex-1 flex-col gap-6 p-6 has-[>[data-full-bleed]]:max-w-none has-[>[data-full-bleed]]:p-0">{children}</div>
        </main>
      </SidebarInset>
    </SidebarProvider>
  );
}

"use client";

import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export type PageTab = { value: string; label: string; icon?: LucideIcon; content: ReactNode };

type PageTabsProps = { tabs: readonly PageTab[]; value?: string; onValueChange?: (value: string) => void };

export function PageTabs({ tabs, value, onValueChange }: PageTabsProps) {
  const first = tabs[0];
  if (!first) return null;

  const change = (next: unknown) => {
    if (typeof next === "string") onValueChange?.(next);
  };

  return (
    <Tabs defaultValue={first.value} value={value} onValueChange={change} className="flex flex-col gap-5">
      <TabsList className="h-9 items-stretch gap-0 overflow-hidden rounded-lg border bg-card p-0">
        {tabs.map(({ value, label, icon: Icon }) => (
          <TabsTrigger key={value} value={value} className="h-full flex-none rounded-none border-0 border-l border-l-border px-4 first:border-l-0 data-active:bg-primary data-active:text-primary-foreground data-active:shadow-none">
            {Icon ? <Icon /> : null}
            {label}
          </TabsTrigger>
        ))}
      </TabsList>
      {tabs.map(({ value, content }) => (
        <TabsContent key={value} value={value}>
          {content}
        </TabsContent>
      ))}
    </Tabs>
  );
}

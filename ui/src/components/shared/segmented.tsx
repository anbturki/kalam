"use client";

import type { LucideIcon } from "lucide-react";

import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";

export type SegmentedOption<T extends string> = { value: T; label: string; count?: number; icon?: LucideIcon };

type SegmentedProps<T extends string> = {
  label: string;
  value: T;
  options: readonly SegmentedOption<T>[];
  onChange: (value: T) => void;
};

export function Segmented<T extends string>({ label, value, options, onChange }: SegmentedProps<T>) {
  const pick = (next: string[]) => {
    const match = options.find((option) => option.value === next[0]);
    if (match) onChange(match.value);
  };

  return (
    <ToggleGroup aria-label={label} value={[value]} onValueChange={pick} spacing={0} className="items-stretch overflow-hidden rounded-lg border bg-card p-0">
      {options.map(({ value: optionValue, label: text, count, icon: Icon }) => (
        <ToggleGroupItem
          key={optionValue}
          value={optionValue}
          className="h-8 gap-1.5 rounded-none border-0 border-l border-l-border px-4 text-muted-foreground first:border-l-0 hover:bg-transparent aria-pressed:bg-primary aria-pressed:text-primary-foreground"
        >
          {Icon ? <Icon /> : null}
          {text}
          {count === undefined ? null : <span className="text-xs tabular-nums opacity-70">{count}</span>}
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  );
}

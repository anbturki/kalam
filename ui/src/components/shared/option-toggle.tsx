"use client";

import { Segmented } from "@/components/shared/segmented";

type OptionToggleProps<T extends string> = {
  label: string;
  value: T;
  options: readonly T[];
  onChange: (value: T) => void;
};

export function OptionToggle<T extends string>({ label, value, options, onChange }: OptionToggleProps<T>) {
  return (
    <Segmented
      label={label}
      value={value}
      options={options.map((option) => ({ value: option, label: option }))}
      onChange={onChange}
    />
  );
}

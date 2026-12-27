"use client";

import { Field, FieldLabel } from "@/components/ui/field";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

type OptionSelectProps<T extends string> = {
  label: string;
  value: T;
  options: readonly T[];
  labels?: Readonly<Record<T, string>>;
  onChange: (value: T) => void;
};

export function OptionSelect<T extends string>({ label, value, options, labels, onChange }: OptionSelectProps<T>) {
  const pick = (next: string | null) => {
    const match = options.find((option) => option === next);
    if (match) onChange(match);
  };

  return (
    <Field>
      <FieldLabel>{label}</FieldLabel>
      <Select value={value} onValueChange={pick}>
        <SelectTrigger className="w-full">
          <SelectValue>{labels?.[value] ?? value}</SelectValue>
        </SelectTrigger>
        <SelectContent>
          <SelectGroup>
            {options.map((option) => (
              <SelectItem key={option} value={option}>
                {labels?.[option] ?? option}
              </SelectItem>
            ))}
          </SelectGroup>
        </SelectContent>
      </Select>
    </Field>
  );
}

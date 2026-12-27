"use client";

import { GitCompare } from "lucide-react";
import { useMemo, useState } from "react";

import { OptionSelect } from "@/components/shared/option-select";
import { Badge } from "@/components/ui/badge";
import type { StepRow } from "@/lib/api";
import { changeCounts, DIFF_KIND, wordDiff, type DiffKind } from "@/lib/diff";
import { STEP_KIND, STEP_STATUS } from "@/lib/constants";
import { cn } from "@/lib/utils";
import { textDir } from "@/lib/bidi";

const TEXT_KINDS: readonly string[] = [STEP_KIND.LLM, STEP_KIND.DIRECTION, STEP_KIND.NORMALIZE];

const SEGMENT_STYLE: Record<DiffKind, string> = {
  [DIFF_KIND.SAME]: "",
  [DIFF_KIND.ADDED]: "rounded-sm bg-success/15 text-success",
  [DIFF_KIND.REMOVED]: "rounded-sm bg-destructive/15 text-destructive line-through",
};

function textSteps(steps: readonly StepRow[]): StepRow[] {
  return steps.filter((step) => step.status === STEP_STATUS.DONE && TEXT_KINDS.includes(step.kind) && step.output);
}

export function hasStepDiff(steps: readonly StepRow[]): boolean {
  return textSteps(steps).length >= 2;
}

export function StepDiff({ steps }: { steps: readonly StepRow[] }) {
  const candidates = textSteps(steps);
  const ids = candidates.map((step) => step.step_id);
  const [picked, setPicked] = useState<{ before: string | null; after: string | null }>({ before: null, after: null });

  const before = picked.before && ids.includes(picked.before) ? picked.before : (ids[ids.length - 2] ?? "");
  const after = picked.after && ids.includes(picked.after) ? picked.after : (ids[ids.length - 1] ?? "");
  const outputOf = (id: string) => candidates.find((step) => step.step_id === id)?.output ?? "";
  const beforeText = outputOf(before);
  const afterText = outputOf(after);

  const segments = useMemo(() => wordDiff(beforeText, afterText), [beforeText, afterText]);
  const counts = changeCounts(segments);

  return (
    <section className="flex flex-col gap-3 rounded-xl border bg-card p-5">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="flex items-center gap-2 text-sm font-medium">
          <GitCompare className="size-4 text-muted-foreground" />
          What changed
        </h2>
        <Badge variant="secondary" className="text-success">
          +{counts.added}
        </Badge>
        <Badge variant="secondary" className="text-destructive">
          -{counts.removed}
        </Badge>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <OptionSelect label="From" value={before} options={ids} onChange={(id) => setPicked((previous) => ({ ...previous, before: id }))} />
        <OptionSelect label="To" value={after} options={ids} onChange={(id) => setPicked((previous) => ({ ...previous, after: id }))} />
      </div>
      <p className="whitespace-pre-wrap rounded-lg bg-muted p-3 text-base leading-8" dir={textDir(segments.map((segment) => segment.text).join(""))} data-testid="step-diff">
        {segments.map((segment, index) => (
          <span key={index} className={cn(SEGMENT_STYLE[segment.kind])}>
            {segment.text}
          </span>
        ))}
      </p>
    </section>
  );
}

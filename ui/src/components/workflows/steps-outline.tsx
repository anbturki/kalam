import { ArrowLeftRight, BookMarked, ScanText, Search, Sparkles, SpellCheck, type LucideIcon } from "lucide-react";

import type { WorkflowSummary } from "@/lib/api";
import { STEP_KIND } from "@/lib/constants";

const KIND: Record<string, { icon: LucideIcon; label: string }> = {
  [STEP_KIND.LLM]: { icon: Sparkles, label: "Model prompt" },
  [STEP_KIND.FIND]: { icon: Search, label: "Corpus lookup" },
  [STEP_KIND.COVER]: { icon: ScanText, label: "Word coverage" },
  [STEP_KIND.DIRECTION]: { icon: ArrowLeftRight, label: "Direction marks" },
  [STEP_KIND.GLOSSARY]: { icon: BookMarked, label: "Glossary terms" },
  [STEP_KIND.NORMALIZE]: { icon: SpellCheck, label: "Spelling cleanup" },
};

export function StepsOutline({ steps }: { steps: WorkflowSummary["steps"] }) {
  return (
    <ol className="flex flex-col divide-y rounded-xl border bg-card">
      {steps.map((step, index) => {
        const { icon: Icon, label } = KIND[step.kind] ?? { icon: Sparkles, label: step.kind };
        return (
          <li key={step.id} className="flex items-center gap-3 px-4 py-3">
            <span className="flex size-7 items-center justify-center rounded-full bg-accent text-xs font-medium tabular-nums text-accent-foreground">
              {index + 1}
            </span>
            <Icon className="size-4 text-muted-foreground" />
            <span className="font-medium">{step.id}</span>
            <span className="ml-auto text-sm text-muted-foreground">{label}</span>
          </li>
        );
      })}
    </ol>
  );
}

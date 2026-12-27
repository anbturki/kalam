import { ArrowLeftRight, BookMarked, Check, ScanText, Search, Sparkles, SpellCheck, TriangleAlert, type LucideIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Spinner } from "@/components/ui/spinner";
import type { StepRow } from "@/lib/api";
import { STEP_KIND, STEP_STATUS } from "@/lib/constants";
import { cn } from "@/lib/utils";

const KIND_ICON: Record<string, LucideIcon> = {
  [STEP_KIND.LLM]: Sparkles,
  [STEP_KIND.FIND]: Search,
  [STEP_KIND.COVER]: ScanText,
  [STEP_KIND.DIRECTION]: ArrowLeftRight,
  [STEP_KIND.GLOSSARY]: BookMarked,
  [STEP_KIND.NORMALIZE]: SpellCheck,
};

function StatusDot({ status }: { status: StepRow["status"] }) {
  const base = "relative z-10 flex size-7 shrink-0 items-center justify-center rounded-full border-2 bg-background";
  if (status === STEP_STATUS.RUNNING) {
    return (
      <span className={cn(base, "border-primary")}>
        <Spinner className="size-3.5 text-primary" />
      </span>
    );
  }
  if (status === STEP_STATUS.FAILED) {
    return (
      <span className={cn(base, "border-destructive")}>
        <TriangleAlert className="size-3.5 text-destructive" />
      </span>
    );
  }
  return (
    <span className={cn(base, "border-success bg-success text-primary-foreground")}>
      <Check className="size-3.5" />
    </span>
  );
}

export function StepRows({ steps }: { steps: StepRow[] }) {
  return (
    <ol className="flex flex-col">
      {steps.map((step, index) => {
        const Icon = KIND_ICON[step.kind] ?? Sparkles;
        const last = index === steps.length - 1;
        return (
          <li key={step.step_id} className="relative flex gap-3 pb-3">
            {last ? null : <span className="absolute left-3.5 top-7 h-full w-px -translate-x-1/2 bg-border" aria-hidden />}
            <StatusDot status={step.status} />
            <details className="min-w-0 flex-1">
              <summary className="flex min-h-7 cursor-pointer list-none flex-wrap items-center gap-2 text-sm">
                <span className="font-medium">{step.step_id}</span>
                <Badge variant="outline">
                  <Icon data-icon="inline-start" />
                  {step.kind}
                </Badge>
                {step.seconds !== undefined ? <span className="text-xs text-muted-foreground tabular-nums">{step.seconds}s</span> : null}
                {step.error ? <span className="truncate text-xs text-destructive">{step.error}</span> : null}
              </summary>
              {step.output ? (
                <pre className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap rounded-lg bg-muted p-3 text-xs leading-relaxed" dir="auto">
                  {step.output}
                </pre>
              ) : null}
            </details>
          </li>
        );
      })}
    </ol>
  );
}

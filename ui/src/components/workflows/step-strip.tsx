import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import type { StepRow } from "@/lib/api";
import { STEP_STATUS } from "@/lib/constants";
import { cn } from "@/lib/utils";

const SEGMENT_STYLE = {
  [STEP_STATUS.DONE]: "bg-success",
  [STEP_STATUS.FAILED]: "bg-destructive",
  [STEP_STATUS.RUNNING]: "animate-pulse bg-primary",
} as const;

type StepStripProps = { steps: readonly StepRow[]; total: number };

export function StepStrip({ steps, total }: StepStripProps) {
  const slots = Math.max(total, steps.length);
  return (
    <div className="flex items-center gap-0.5" role="img" aria-label={`${steps.length} of ${slots} steps`}>
      {Array.from({ length: slots }, (_, index) => {
        const step = steps[index];
        const style = step ? SEGMENT_STYLE[step.status] : "bg-muted";
        return (
          <Tooltip key={index}>
            <TooltipTrigger render={<span className={cn("h-2 w-2.5 rounded-[2px]", style)} />} />
            <TooltipContent>{step ? `${step.step_id}${step.seconds === undefined ? "" : ` · ${step.seconds}s`}` : "Not reached"}</TooltipContent>
          </Tooltip>
        );
      })}
    </div>
  );
}

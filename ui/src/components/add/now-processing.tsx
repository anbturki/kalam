import { Check } from "lucide-react";

import { STEPS, StepSegment, currentStep, stageText } from "@/components/add/stage-steps";
import { VideoThumb } from "@/components/shared/video-thumb";
import { Spinner } from "@/components/ui/spinner";
import { type VideoRow } from "@/lib/add-progress";
import { clock } from "@/lib/format";
import { cn } from "@/lib/utils";
import { textDir } from "@/lib/bidi";

export function NowProcessing({ row }: { row: VideoRow }) {
  const current = currentStep(row.stage);

  return (
    <div className="flex flex-col gap-4 rounded-xl border bg-accent/40 p-3 sm:flex-row">
      <VideoThumb videoId={row.id} title={row.title} className="w-full sm:w-48" />
      <div className="flex min-w-0 flex-1 flex-col gap-3">
        <div className="flex flex-col gap-0.5">
          <span className="text-xs font-medium text-primary">Working on this video</span>
          <p className="line-clamp-2 font-medium leading-snug" dir={textDir(row.title)}>
            {row.title}
          </p>
          <span className="text-xs text-muted-foreground tabular-nums">
            {row.duration ? clock(row.duration) : ""} {row.stage ? `- ${stageText(row)}` : ""}
          </span>
        </div>
        <ol className="mt-auto flex items-center gap-2">
          {STEPS.map((step, index) => {
            const done = index < current;
            const active = index === current;
            return (
              <li key={step.stage} className="flex flex-1 flex-col gap-1.5">
                <StepSegment index={index} row={row} />
                <span className={cn("flex items-center gap-1 text-xs text-muted-foreground", active && "font-medium text-foreground")}>
                  {done ? <Check className="size-3 text-success" /> : active ? <Spinner className="size-3" /> : <step.icon className="size-3" />}
                  {step.label}
                  {active && row.percent !== null ? <span className="tabular-nums">{row.percent}%</span> : null}
                </span>
              </li>
            );
          })}
        </ol>
      </div>
    </div>
  );
}

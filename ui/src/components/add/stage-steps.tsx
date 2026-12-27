import { Captions, Download, FileText, Info, Save, type LucideIcon } from "lucide-react";

import { Progress } from "@/components/ui/progress";
import { STAGE, STAGE_LABEL, type Stage, type VideoRow } from "@/lib/add-progress";
import { cn } from "@/lib/utils";

type StepDef = { stage: Stage; label: string; icon: LucideIcon };

export const STEPS: readonly StepDef[] = [
  { stage: STAGE.INFO, label: "Details", icon: Info },
  { stage: STAGE.CAPTIONS, label: "Captions", icon: Captions },
  { stage: STAGE.AUDIO, label: "Download", icon: Download },
  { stage: STAGE.TRANSCRIBING, label: "Transcribe", icon: FileText },
  { stage: STAGE.SAVING, label: "Save", icon: Save },
];

export function currentStep(stage: string | null): number {
  const index = STEPS.findIndex((step) => step.stage === stage);
  return index < 0 ? 0 : index;
}

function withPercent(label: string, percent: number | null): string {
  return percent === null ? label : `${label} ${percent}%`;
}

export function stageText(row: VideoRow): string {
  const label = row.stage ? (STAGE_LABEL[row.stage] ?? row.stage) : "";
  return withPercent(label, row.percent);
}

export function stepText(row: VideoRow): string {
  return withPercent(STEPS[currentStep(row.stage)].label, row.percent);
}

function segmentValue(index: number, current: number, percent: number | null): number {
  if (index < current) return 100;
  if (index > current) return 0;
  return percent ?? 100;
}

export function StepSegment({ index, row }: { index: number; row: VideoRow }) {
  const current = currentStep(row.stage);
  const waitingOnTotal = index === current && row.percent === null;
  return (
    <Progress
      value={segmentValue(index, current, row.percent)}
      aria-label={STEPS[index].label}
      className={cn(
        "flex-1 [&_[data-slot=progress-track]]:h-1.5",
        index < current && "[&_[data-slot=progress-indicator]]:bg-success",
        waitingOnTotal && "animate-pulse",
      )}
    />
  );
}

export function StepTrack({ row, className }: { row: VideoRow; className?: string }) {
  return (
    <div className={cn("flex items-center gap-1", className)}>
      {STEPS.map((step, index) => (
        <StepSegment key={step.stage} index={index} row={row} />
      ))}
    </div>
  );
}

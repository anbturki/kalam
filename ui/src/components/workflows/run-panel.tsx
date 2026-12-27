"use client";

import { Check, TriangleAlert } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Spinner } from "@/components/ui/spinner";
import { WorkflowCanvas } from "@/components/workflows/workflow-canvas";
import { ResultCard } from "@/components/workflows/result-card";
import { hasStepDiff, StepDiff } from "@/components/workflows/step-diff";
import { StepRows } from "@/components/workflows/step-rows";
import { isRunning, useRunStream } from "@/hooks/use-run-stream";
import type { WorkflowSummary } from "@/lib/api";
import { STEP_STATUS } from "@/lib/constants";

type RunPanelProps = { jobId: string; workflow: WorkflowSummary | undefined };

export function RunPanel({ jobId, workflow }: RunPanelProps) {
  const totalSteps = workflow?.steps.length ?? 0;
  const { steps, result, error, status } = useRunStream(jobId);
  const running = isRunning(status);
  const finished = steps.filter((step) => step.status === STEP_STATUS.DONE).length;
  const percent = totalSteps === 0 ? 0 : Math.min(100, (finished / totalSteps) * 100);

  return (
    <div className="flex flex-col gap-4 rounded-xl border bg-card p-5">
      <div className="flex items-center gap-3">
        <Badge variant={error ? "destructive" : "secondary"}>
          {running ? <Spinner data-icon="inline-start" /> : error ? <TriangleAlert data-icon="inline-start" /> : <Check data-icon="inline-start" />}
          {running ? "Running" : error ? "Failed" : "Done"}
        </Badge>
        <span className="text-sm text-muted-foreground tabular-nums">
          {finished} of {totalSteps} steps
        </span>
        <Progress value={percent} className="ml-auto max-w-48" />
      </div>
      {workflow ? <WorkflowCanvas workflow={workflow} live={steps} result={result} /> : null}
      <StepRows steps={steps} />
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      {hasStepDiff(steps) ? <StepDiff steps={steps} /> : null}
      {result ? <ResultCard text={result} /> : null}
    </div>
  );
}

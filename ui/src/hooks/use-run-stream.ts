"use client";

import { useMemo } from "react";

import { useJob } from "@/hooks/use-job";
import type { JobEvent, StepRow } from "@/lib/api";
import { JOB_EVENT, JOB_STATUS, type JobStatus } from "@/lib/constants";

type RunStream = {
  runId: string | null;
  steps: StepRow[];
  result: string | null;
  error: string | null;
  status: JobStatus;
};

function foldEvents(events: JobEvent[]): Omit<RunStream, "status"> {
  const steps = new Map<string, StepRow>();
  let runId: string | null = null;
  let result: string | null = null;
  let error: string | null = null;
  for (const event of events) {
    if (event.event === JOB_EVENT.RUN) runId = event.run_id;
    if (event.event === JOB_EVENT.STEP) steps.set(event.step_id, event);
    if (event.event === JOB_EVENT.RESULT) result = event.result;
    if (event.event === JOB_EVENT.ERROR) error = event.message;
  }
  return { runId, steps: [...steps.values()], result, error };
}

export function useRunStream(jobId: string): RunStream {
  const { events, status } = useJob(jobId);
  const folded = useMemo(() => foldEvents(events), [events]);
  return { ...folded, status };
}

export function isRunning(status: JobStatus): boolean {
  return status !== JOB_STATUS.DONE && status !== JOB_STATUS.FAILED;
}

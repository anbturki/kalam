import type { RunRecord } from "@/lib/api";
import { JOB_STATUS, type JobStatus } from "@/lib/constants";

export type WorkflowActivity = { runs: number; last: RunRecord | null; recent: RunRecord[] };

const RECENT_KEPT = 12;

export function activityByWorkflow(records: RunRecord[]): Map<string, WorkflowActivity> {
  const activity = new Map<string, WorkflowActivity>();
  for (const record of records) {
    const known = activity.get(record.workflow);
    const recent = known?.recent ?? [];
    if (recent.length < RECENT_KEPT) recent.push(record);
    activity.set(record.workflow, { runs: (known?.runs ?? 0) + 1, last: known?.last ?? record, recent });
  }
  return activity;
}

const JOB_STATUSES: readonly string[] = Object.values(JOB_STATUS);

function isJobStatus(value: string): value is JobStatus {
  return JOB_STATUSES.includes(value);
}

export function runStatus(record: RunRecord): JobStatus {
  return isJobStatus(record.status) ? record.status : JOB_STATUS.FAILED;
}

export function firstInput(record: RunRecord): string {
  const [first] = Object.values(record.inputs);
  return (first ?? "").trim();
}

export function runSeconds(record: RunRecord): number {
  return record.steps.reduce((sum, step) => sum + (step.seconds ?? 0), 0);
}

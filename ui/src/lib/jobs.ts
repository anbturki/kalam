import type { Job } from "@/lib/api";
import { JOB_KIND, JOB_STATUS, type JobKind, type JobStatus } from "@/lib/constants";

export const KIND_LABEL: Record<JobKind, string> = {
  add: "Add videos",
  sync: "Sync videos",
  index: "Index",
  embed: "Embed",
  eval: "Evaluate search",
  import: "Import files",
  workflow: "Workflow",
  transcribe: "Transcribe",
  translate: "Translate",
};

export const STATUS_LABEL: Record<JobStatus, string> = {
  queued: "Queued",
  running: "Running",
  done: "Done",
  failed: "Failed",
  cancelled: "Cancelled",
};

export const ACTIVE_STATUSES: readonly JobStatus[] = [JOB_STATUS.QUEUED, JOB_STATUS.RUNNING];

/** An uploaded file is deleted after its import, so there is nothing left to retry with. */
export function canRetry(job: Job): boolean {
  if (job.kind === JOB_KIND.IMPORT) return false;
  return job.status === JOB_STATUS.FAILED || job.status === JOB_STATUS.CANCELLED;
}

export function isActive(job: Job): boolean {
  return ACTIVE_STATUSES.includes(job.status);
}

export function percent(job: Job): number | null {
  const { done = 0, total = 0 } = job.progress;
  return total > 0 ? Math.min(100, (done / total) * 100) : null;
}

export const STALE_AFTER_SECONDS = 300;

export function idleSeconds(job: Job, now: number): number | null {
  return job.live?.last_event_at ? Math.max(0, now / 1000 - job.live.last_event_at) : null;
}

export function remainingVideos(job: Job): number {
  const { done = 0, total = 0 } = job.progress;
  return Math.max(0, total - done);
}

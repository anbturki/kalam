"use client";

import { Progress, ProgressLabel, ProgressValue } from "@/components/ui/progress";
import { Spinner } from "@/components/ui/spinner";
import { usePoll } from "@/hooks/use-poll";
import { api, type Job } from "@/lib/api";
import { JOB_STATUS } from "@/lib/constants";
import { formatNumber } from "@/lib/format";

const QUEUE_POLL_MS = 5000;

function queueAhead(job: Job, jobs: Job[] | null): Job[] {
  if (!jobs) return [];
  const open = new Set<string>([JOB_STATUS.QUEUED, JOB_STATUS.RUNNING]);
  return jobs.filter((other) => other.id !== job.id && open.has(other.status) && other.created_at < job.created_at);
}

export function JobWaiting({ job }: { job: Job }) {
  const jobs = usePoll("jobs", api.jobs, QUEUE_POLL_MS);
  const queued = job.status === JOB_STATUS.QUEUED;
  const ahead = queueAhead(job, jobs.data);
  const done = job.progress.done ?? 0;
  const total = job.progress.total ?? 0;

  if (queued) {
    return (
      <p className="flex items-center gap-2 text-sm text-muted-foreground">
        <Spinner />
        {ahead.length > 0
          ? `Queued: ${formatNumber(ahead.length)} job${ahead.length === 1 ? "" : "s"} ahead. Running now: ${ahead[0].title}.`
          : "Queued: starting in a moment."}
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {total ? (
        <Progress value={done} max={total}>
          <ProgressLabel>Progress so far</ProgressLabel>
          <ProgressValue>{() => `${formatNumber(done)} / ${formatNumber(total)}`}</ProgressValue>
        </Progress>
      ) : null}
      <p className="flex items-center gap-2 text-sm text-muted-foreground">
        <Spinner />
        {job.events
          ? `Loading the ${formatNumber(job.events)} steps recorded so far ...`
          : "Starting. Reading the list of videos can take a minute for a large channel."}
      </p>
    </div>
  );
}

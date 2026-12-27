"use client";

import Link from "next/link";
import { Ban } from "lucide-react";

import { prefetchJob } from "@/hooks/use-job";
import { RetryButton } from "@/components/jobs/retry-button";
import { StatusBadge } from "@/components/jobs/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Spinner } from "@/components/ui/spinner";
import { STAGE_LABEL } from "@/lib/add-progress";
import { api, type Job } from "@/lib/api";
import { duration, formatNumber, secondsBetween } from "@/lib/format";
import { KIND_LABEL, STALE_AFTER_SECONDS, canRetry, idleSeconds, isActive, percent } from "@/lib/jobs";
import { textDir } from "@/lib/bidi";
import { cn } from "@/lib/utils";

type JobRowProps = { job: Job; now: number; onChange: () => void };

function LiveLine({ job, now }: { job: Job; now: number }) {
  const live = job.live;
  if (!live) return null;
  const stage = live.stage ? (STAGE_LABEL[live.stage] ?? live.stage) : "Waiting for the next step";
  const percentText = live.percent !== null && live.percent < 100 ? ` ${live.percent}%` : "";
  const idle = idleSeconds(job, now);
  const stalled = idle !== null && idle > STALE_AFTER_SECONDS;

  return (
    <div className="flex flex-col gap-1 text-xs">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <span className="flex items-center gap-1.5 text-foreground">
          <Spinner className="size-3" />
          {live.position !== null && live.of !== null ? `Video ${formatNumber(live.position)} of ${formatNumber(live.of)}: ` : ""}
          {stage}
          {percentText}
        </span>
        {live.videos_per_minute !== null ? (
          <span className="text-muted-foreground tabular-nums">{live.videos_per_minute} videos/min</span>
        ) : null}
        {live.eta_seconds !== null ? (
          <span className="text-muted-foreground tabular-nums">about {duration(live.eta_seconds)} left</span>
        ) : null}
      </div>
      {stalled ? (
        <span className="text-warning tabular-nums">
          No new step for {duration(idle)}. Long videos can take a while to transcribe; it is still running.
        </span>
      ) : null}
    </div>
  );
}

export function JobRow({ job, now, onChange }: JobRowProps) {
  const share = percent(job);
  const active = isActive(job);
  const { done = 0, total = 0 } = job.progress;
  const cancel = async () => {
    await api.cancelJob(job.id);
    onChange();
  };

  return (
    <li className={cn("flex items-start gap-4 px-4 py-3", active && "border-l-2 border-l-primary bg-primary/5")}>
      <div className="flex min-w-0 flex-1 flex-col gap-2">
        <div className="flex items-center gap-2">
          <Link
            href={`/jobs/${job.id}`}
            className="truncate font-medium hover:text-primary"
            dir={textDir(job.title)}
            onPointerEnter={() => void prefetchJob(job.id).catch(() => undefined)}
          >
            {job.title}
          </Link>
          <Badge variant="outline" className="shrink-0">
            {KIND_LABEL[job.kind]}
          </Badge>
        </div>
        {share !== null ? (
          <div className="flex items-center gap-3">
            <Progress value={share} className="w-full max-w-sm" />
            <span className="text-xs text-muted-foreground tabular-nums">
              {Math.floor(share)}% · {formatNumber(done)} of {formatNumber(total)}
            </span>
          </div>
        ) : null}
        {active ? <LiveLine job={job} now={now} /> : null}
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground tabular-nums">
          <span>{job.started_at ? `Started ${new Date(job.started_at).toLocaleString()}` : "Not started yet"}</span>
          {job.started_at ? (
            <span>
              {active ? "Running for" : "Took"} {duration(secondsBetween(job.started_at, job.finished_at))}
            </span>
          ) : null}
        </div>
        {job.error ? <span className="line-clamp-2 text-xs text-destructive">{job.error}</span> : null}
      </div>
      <div className="flex shrink-0 items-center gap-2">
        <StatusBadge status={job.status} />
        {active ? (
          <Button variant="outline" size="sm" onClick={() => void cancel()}>
            <Ban data-icon="inline-start" />
            Cancel
          </Button>
        ) : null}
        {canRetry(job) ? <RetryButton job={job} /> : null}
      </div>
    </li>
  );
}

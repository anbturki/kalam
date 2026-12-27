"use client";

import { ListChecks } from "lucide-react";
import { useEffect, useState } from "react";

import { JobRow } from "@/components/jobs/job-row";
import { EmptyState } from "@/components/layout/empty-state";
import { PageHeader } from "@/components/layout/page-header";
import { Segmented } from "@/components/shared/segmented";
import { Skeleton } from "@/components/ui/skeleton";
import { usePoll } from "@/hooks/use-poll";
import { api, type Job } from "@/lib/api";
import { JOB_STATUS } from "@/lib/constants";
import { duration, formatNumber } from "@/lib/format";
import { isActive, remainingVideos } from "@/lib/jobs";

const POLL_MS = 3000;
const FILTER = { ACTIVE: "active", DONE: "done", PROBLEMS: "problems", ALL: "all" } as const;
type Filter = (typeof FILTER)[keyof typeof FILTER];

const LABEL: Record<Filter, string> = { active: "Active", done: "Done", problems: "Failed", all: "All" };

const MATCH: Record<Filter, (job: Job) => boolean> = {
  active: isActive,
  done: (job) => job.status === JOB_STATUS.DONE,
  problems: (job) => job.status === JOB_STATUS.FAILED || job.status === JOB_STATUS.CANCELLED,
  all: () => true,
};

const CLOCK_MS = 1000;

function useNow(): number {
  const [now, setNow] = useState(0);
  useEffect(() => {
    const tick = () => setNow(Date.now());
    tick();
    const timer = setInterval(tick, CLOCK_MS);
    return () => clearInterval(timer);
  }, []);
  return now;
}

function ActiveSummary({ jobs }: { jobs: Job[] }) {
  const active = jobs.filter(isActive);
  if (active.length === 0) return null;
  const left = active.reduce((sum, job) => sum + remainingVideos(job), 0);
  const slowest = Math.max(0, ...active.map((job) => job.live?.eta_seconds ?? 0));
  return (
    <p className="text-sm text-muted-foreground tabular-nums">
      {active.length} running · {formatNumber(left)} videos left
      {slowest > 0 ? ` · about ${duration(slowest)} until the last one finishes` : ""}
    </p>
  );
}

export function JobsView() {
  const jobs = usePoll("jobs", api.jobs, POLL_MS);
  const now = useNow();
  const [filter, setFilter] = useState<Filter>(FILTER.ACTIVE);
  const shown = (jobs.data ?? []).filter(MATCH[filter]);
  const count = (key: Filter) => (jobs.data ?? []).filter(MATCH[key]).length;

  return (
    <>
      <PageHeader title="Jobs" description="Every import, sync and run is a job. They keep running when you close the page." />
      <Segmented
        label="Filter jobs"
        value={filter}
        options={Object.values(FILTER).map((value) => ({ value, label: LABEL[value], count: count(value) }))}
        onChange={setFilter}
      />
      <ActiveSummary jobs={jobs.data ?? []} />
      {jobs.error ? <p className="text-sm text-destructive">{jobs.error}</p> : null}
      {!jobs.data && !jobs.error ? <Skeleton className="h-48 w-full rounded-xl" /> : null}
      {jobs.data && shown.length === 0 ? (
        <EmptyState icon={ListChecks} title="No jobs here" description="Jobs you start from Add videos, Translate or Evaluate show up in this list." />
      ) : null}
      {shown.length > 0 ? (
        <ul className="flex flex-col divide-y rounded-xl border bg-card">
          {shown.map((job) => (
            <JobRow key={job.id} job={job} now={now} onChange={() => undefined} />
          ))}
        </ul>
      ) : null}
    </>
  );
}

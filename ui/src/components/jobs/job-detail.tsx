"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useEffect } from "react";

import { JobPanel } from "@/components/jobs/job-panel";
import { RetryButton } from "@/components/jobs/retry-button";
import { StatusBadge } from "@/components/jobs/status-badge";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { prefetchJob } from "@/hooks/use-job";
import { usePoll } from "@/hooks/use-poll";
import { api } from "@/lib/api";
import { KIND_LABEL, canRetry } from "@/lib/jobs";

const POLL_MS = 3000;

export function JobDetail({ jobId }: { jobId: string }) {
  const job = usePoll(`job:${jobId}`, () => api.job(jobId), POLL_MS);
  useEffect(() => {
    prefetchJob(jobId).catch(() => undefined);
  }, [jobId]);

  return (
    <>
      <Button variant="ghost" size="sm" className="w-fit" nativeButton={false} render={<Link href="/jobs" />}>
        <ArrowLeft data-icon="inline-start" />
        Jobs
      </Button>
      {job.error ? <p className="text-sm text-destructive">{job.error}</p> : null}
      {!job.data && !job.error ? <Skeleton className="h-32 w-full rounded-xl" /> : null}
      {job.data ? (
        <>
          <PageHeader title={job.data.title} description={KIND_LABEL[job.data.kind]} actions={
              <div className="flex items-center gap-3">
                {canRetry(job.data) ? <RetryButton job={job.data} /> : null}
                <StatusBadge status={job.data.status} />
              </div>
            }
          />
          <JobPanel jobId={jobId} />
        </>
      ) : null}
    </>
  );
}

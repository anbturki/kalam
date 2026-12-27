"use client";

import { FileUp, Link2, ListChecks } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { FilesForm } from "@/components/add/files-form";
import { LinksForm } from "@/components/add/links-form";
import { ToolsStatus } from "@/components/add/tools-status";
import { JobPanel } from "@/components/jobs/job-panel";
import { PageHeader } from "@/components/layout/page-header";
import { PageTabs } from "@/components/shared/page-tabs";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { useAsync } from "@/hooks/use-async";
import { api, type Job } from "@/lib/api";
import { JOB_STATUS, type JobKind } from "@/lib/constants";

const INGEST_KINDS: readonly JobKind[] = ["add", "sync", "import"];
const SOURCE_TABS = { LINKS: "links", FILES: "files" } as const;

export function AddView() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState<string | null>(null);

  const earlier = useAsync("jobs", api.jobs);

  const addJob = (job: Job) => {
    setError(null);
    setJobs((current) => [job, ...current]);
  };

  const sessionIds = new Set(jobs.map((job) => job.id));
  const inFlight = (earlier.data ?? []).filter(
    (job) => INGEST_KINDS.includes(job.kind) && job.status !== JOB_STATUS.DONE && job.status !== JOB_STATUS.FAILED && !sessionIds.has(job.id),
  );
  const panels = [...jobs, ...inFlight];

  return (
    <>
      <PageHeader
        title="Add videos"
        description="Bring in a video, playlist or channel by link, or your own captions and recordings."
        actions={
          <div className="flex items-center gap-3">
            <ToolsStatus />
            <Button variant="outline" size="sm" nativeButton={false} render={<Link href="/jobs" />}>
              <ListChecks data-icon="inline-start" />
              All jobs
            </Button>
          </div>
        }
      />
      <PageTabs
        tabs={[
          { value: SOURCE_TABS.LINKS, label: "Links", icon: Link2, content: <LinksForm onJob={addJob} onError={setError} /> },
          { value: SOURCE_TABS.FILES, label: "Files", icon: FileUp, content: <FilesForm onJob={addJob} onError={setError} /> },
        ]}
      />
      {error ? (
        <Alert variant="destructive">
          <AlertTitle>Could not start</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      <div className="flex flex-col gap-4">
        {panels.map((job) => (
          <JobPanel key={job.id} jobId={job.id} />
        ))}
      </div>
    </>
  );
}

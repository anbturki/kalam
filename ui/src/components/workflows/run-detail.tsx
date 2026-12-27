"use client";

import Link from "next/link";
import { useCallback } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { Breadcrumb, BreadcrumbItem, BreadcrumbLink, BreadcrumbList, BreadcrumbPage, BreadcrumbSeparator } from "@/components/ui/breadcrumb";
import { Skeleton } from "@/components/ui/skeleton";
import { ResultCard } from "@/components/workflows/result-card";
import { WorkflowCanvas } from "@/components/workflows/workflow-canvas";
import { RunPanel } from "@/components/workflows/run-panel";
import { hasStepDiff, StepDiff } from "@/components/workflows/step-diff";
import { StepRows } from "@/components/workflows/step-rows";
import { useAsync } from "@/hooks/use-async";
import { StatusBadge } from "@/components/jobs/status-badge";
import { runStatus } from "@/lib/workflows";
import { api, type RunRecord, type WorkflowSummary } from "@/lib/api";
import { JOB_STATUS } from "@/lib/constants";
import { timeAgo } from "@/lib/format";

const FINISHED_RUN: readonly string[] = [JOB_STATUS.DONE, JOB_STATUS.FAILED];

function SavedRun({ workflow, record }: { workflow: WorkflowSummary | undefined; record: RunRecord }) {
  return (
    <div className="flex flex-col gap-4 rounded-xl border bg-card p-5">
      <div className="flex items-center gap-3">
        <StatusBadge status={runStatus(record)} />
        <span className="text-sm text-muted-foreground tabular-nums">{record.steps.length} steps</span>
      </div>
      {workflow ? <WorkflowCanvas workflow={workflow} live={record.steps} result={record.result} /> : null}
      <StepRows steps={record.steps} />
      {hasStepDiff(record.steps) ? <StepDiff steps={record.steps} /> : null}
      {record.result ? <ResultCard text={record.result} /> : null}
    </div>
  );
}

type RunDetailProps = { workflow: string; runId: string };

export function RunDetail({ workflow, runId }: RunDetailProps) {
  const workflows = useAsync("workflows", api.workflows);
  const loadJob = useCallback(() => api.job(runId), [runId]);
  const job = useAsync(`job:${runId}`, loadJob);
  const loadRecord = useCallback(() => api.run(runId), [runId]);
  const record = useAsync(`run:${runId}`, loadRecord);

  const summary = workflows.data?.find((candidate) => candidate.name === workflow);
  const saved = record.data && FINISHED_RUN.includes(record.data.status) ? record.data : null;
  const title = summary?.title ?? workflow;

  return (
    <>
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink render={<Link href="/workflows" />}>Workflows</BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbLink render={<Link href={`/workflows/${workflow}`} />}>{title}</BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>Run</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>
      <PageHeader title={title} description={job.data ? `Started ${timeAgo(job.data.created_at)}` : undefined} />
      {saved ? <SavedRun workflow={summary} record={saved} /> : null}
      {!saved && job.data ? <RunPanel jobId={runId} workflow={summary} /> : null}
      {!saved && !job.data && !(job.error && record.error) ? <Skeleton className="h-64 w-full rounded-xl" /> : null}
      {job.error && record.error ? <p className="text-sm text-destructive">This run was not found.</p> : null}
    </>
  );
}

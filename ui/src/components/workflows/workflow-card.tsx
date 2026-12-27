import { ArrowRight, ListChecks, Workflow } from "lucide-react";
import Link from "next/link";

import { StatusBadge } from "@/components/jobs/status-badge";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import type { RunRecord, WorkflowSummary } from "@/lib/api";
import { cn } from "@/lib/utils";
import { JOB_STATUS } from "@/lib/constants";
import { timeAgo } from "@/lib/format";
import { runStatus, type WorkflowActivity } from "@/lib/workflows";

const HEALTH_SLOTS = 12;

function RunHealth({ recent }: { recent: RunRecord[] }) {
  const ordered = [...recent].reverse();
  return (
    <span className="flex items-end gap-0.5" role="img" aria-label="Outcome of the latest runs">
      {Array.from({ length: HEALTH_SLOTS }, (_, index) => {
        const record = ordered[index - (HEALTH_SLOTS - ordered.length)];
        const style = record ? (record.status === JOB_STATUS.DONE ? "bg-success" : "bg-destructive") : "bg-muted";
        return <span key={index} className={cn("h-4 w-1 rounded-[1px]", style)} />;
      })}
    </span>
  );
}

type WorkflowCardProps = { workflow: WorkflowSummary; activity: WorkflowActivity | undefined };

export function WorkflowCard({ workflow, activity }: WorkflowCardProps) {
  const last = activity?.last ?? null;

  return (
    <Link href={`/workflows/${workflow.name}`} className="group rounded-xl outline-none focus-visible:ring-2 focus-visible:ring-ring">
      <Card className="h-full transition-colors group-hover:border-primary/50">
        <CardHeader>
          <span className="mb-2 flex size-9 items-center justify-center rounded-lg bg-accent text-accent-foreground">
            <Workflow className="size-4" />
          </span>
          <CardTitle>{workflow.title}</CardTitle>
          <CardDescription className="line-clamp-2">{workflow.description}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center gap-2">
          <Badge variant="outline">
            <ListChecks data-icon="inline-start" />
            {workflow.steps.length} steps
          </Badge>
          <Badge variant="outline">{activity?.runs ?? 0} runs</Badge>
        </CardContent>
        <CardFooter className="flex-wrap justify-between gap-3 text-xs text-muted-foreground">
          <RunHealth recent={activity?.recent ?? []} />
          {last ? (
            <span className="flex items-center gap-2">
              <StatusBadge status={runStatus(last)} />
              {timeAgo(last.created_at)}
            </span>
          ) : (
            <span>Never run</span>
          )}
          <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" />
        </CardFooter>
      </Card>
    </Link>
  );
}

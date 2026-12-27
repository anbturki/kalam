"use client";

import { Search, Workflow } from "lucide-react";
import { useCallback, useMemo, useState } from "react";

import { EmptyState } from "@/components/layout/empty-state";
import { PageHeader } from "@/components/layout/page-header";
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group";
import { Skeleton } from "@/components/ui/skeleton";
import { WorkflowCard } from "@/components/workflows/workflow-card";
import { useAsync } from "@/hooks/use-async";
import { api, type WorkflowSummary } from "@/lib/api";
import { RUN_HISTORY_LIMIT } from "@/lib/constants";
import { activityByWorkflow } from "@/lib/workflows";

function matches(workflow: WorkflowSummary, query: string): boolean {
  const haystack = `${workflow.title} ${workflow.name} ${workflow.description}`.toLowerCase();
  return haystack.includes(query.trim().toLowerCase());
}

export function WorkflowsList() {
  const workflows = useAsync("workflows", api.workflows);
  const loadRuns = useCallback(() => api.runs(null, RUN_HISTORY_LIMIT), []);
  const runs = useAsync("runs:all", loadRuns);
  const [query, setQuery] = useState("");

  const activity = useMemo(() => activityByWorkflow(runs.data ?? []), [runs.data]);
  const visible = (workflows.data ?? []).filter((workflow) => matches(workflow, query));

  return (
    <>
      <PageHeader
        title="Workflows"
        description="Saved sequences of steps. Open one to run it, see its earlier runs, or change its steps."
      />
      <InputGroup className="max-w-sm">
        <InputGroupAddon>
          <Search />
        </InputGroupAddon>
        <InputGroupInput placeholder="Find a workflow" value={query} onChange={(event) => setQuery(event.target.value)} />
      </InputGroup>
      {workflows.error ? <p className="text-sm text-destructive">{workflows.error}</p> : null}
      {workflows.data === null && !workflows.error ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((slot) => (
            <Skeleton key={slot} className="h-44 rounded-xl" />
          ))}
        </div>
      ) : null}
      {workflows.data && visible.length === 0 ? (
        <EmptyState icon={Workflow} title="No workflows match" description="Try a different word." />
      ) : null}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {visible.map((workflow) => (
          <WorkflowCard key={workflow.name} workflow={workflow} activity={activity.get(workflow.name)} />
        ))}
      </div>
    </>
  );
}

"use client";

import { History, ListChecks, Pencil, Play } from "lucide-react";
import Link from "next/link";

import { PageHeader } from "@/components/layout/page-header";
import { PageTabs } from "@/components/shared/page-tabs";
import { Breadcrumb, BreadcrumbItem, BreadcrumbLink, BreadcrumbList, BreadcrumbPage, BreadcrumbSeparator } from "@/components/ui/breadcrumb";
import { Skeleton } from "@/components/ui/skeleton";
import { WorkflowCanvas } from "@/components/workflows/workflow-canvas";
import { RunForm } from "@/components/workflows/run-form";
import { RunsTable } from "@/components/workflows/runs-table";
import { StepsOutline } from "@/components/workflows/steps-outline";
import { WorkflowEditor } from "@/components/workflows/workflow-editor";
import { useAsync } from "@/hooks/use-async";
import { api } from "@/lib/api";

const TAB = { RUN: "run", RUNS: "runs", STEPS: "steps", EDIT: "edit" } as const;

export function WorkflowDetail({ name }: { name: string }) {
  const workflows = useAsync("workflows", api.workflows);
  const workflow = workflows.data?.find((candidate) => candidate.name === name);

  if (workflows.error) return <p className="text-sm text-destructive">{workflows.error}</p>;
  if (!workflows.data) return <Skeleton className="h-96 w-full rounded-xl" />;
  if (!workflow) return <p className="text-sm text-muted-foreground">There is no workflow called {name}.</p>;

  return (
    <>
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink render={<Link href="/workflows" />}>Workflows</BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>{workflow.title}</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>
      <PageHeader title={workflow.title} description={workflow.description} />
      <PageTabs
        tabs={[
          { value: TAB.RUN, label: "Run", icon: Play, content: <RunForm workflow={workflow} /> },
          { value: TAB.RUNS, label: "Runs", icon: History, content: <RunsTable workflow={workflow.name} stepTotal={workflow.steps.length} /> },
          { value: TAB.STEPS, label: "Steps", icon: ListChecks, content: (
              <div className="flex flex-col gap-4">
                <WorkflowCanvas workflow={workflow} />
                <StepsOutline steps={workflow.steps} />
              </div>
            ), },
          { value: TAB.EDIT, label: "Edit", icon: Pencil, content: <WorkflowEditor name={workflow.name} onSaved={workflows.reload} /> },
        ]}
      />
    </>
  );
}

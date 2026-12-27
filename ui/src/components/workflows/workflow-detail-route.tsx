"use client";

import { use } from "react";

import { WorkflowDetail } from "@/components/workflows/workflow-detail";

export function WorkflowDetailRoute({ params }: { params: Promise<{ name: string }> }) {
  const { name } = use(params);
  return <WorkflowDetail name={decodeURIComponent(name)} />;
}

"use client";

import { use } from "react";

import { RunDetail } from "@/components/workflows/run-detail";

export function RunDetailRoute({ params }: { params: Promise<{ name: string; id: string }> }) {
  const { name, id } = use(params);
  return <RunDetail workflow={decodeURIComponent(name)} runId={id} />;
}

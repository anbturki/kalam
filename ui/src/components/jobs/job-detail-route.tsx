"use client";

import { use } from "react";

import { JobDetail } from "@/components/jobs/job-detail";

export function JobDetailRoute({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return <JobDetail jobId={id} />;
}

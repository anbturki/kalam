"use client";

import { ToolsStatus } from "@/components/add/tools-status";
import { PageHeader } from "@/components/layout/page-header";
import { ActivityCard } from "@/components/overview/activity-card";
import { BreakdownCard } from "@/components/overview/breakdown-card";
import { LatestVideos } from "@/components/overview/latest-videos";
import { PipelineCard } from "@/components/overview/pipeline-card";
import { RunningCard } from "@/components/overview/running-card";
import { StatStrip } from "@/components/overview/stat-strip";
import { Skeleton } from "@/components/ui/skeleton";
import { usePoll } from "@/hooks/use-poll";
import { api } from "@/lib/api";

const REFRESH_MS = 5000;

function byCount(counts: Record<string, number>): [string, number][] {
  return Object.entries(counts).sort((a, b) => b[1] - a[1]);
}

export function OverviewView() {
  const overview = usePoll("overview", api.overview, REFRESH_MS);
  const data = overview.data;

  if (overview.error && !data) return <p className="text-sm text-destructive">{overview.error}</p>;
  if (!data) {
    return (
      <>
        <PageHeader title="Overview" />
        <Skeleton className="h-80 w-full rounded-xl" />
      </>
    );
  }

  return (
    <>
      <PageHeader title="Overview" actions={<ToolsStatus />} />
      <StatStrip overview={data} />
      <div className="grid gap-3 lg:grid-cols-2">
        <PipelineCard overview={data} />
        <RunningCard jobs={data.active_jobs} />
      </div>
      <LatestVideos videos={data.latest} />
      <BreakdownCard
        columns={[
          { title: "Sources", entries: byCount(data.sources) },
          { title: "Channels", entries: data.channels.map(({ channel, videos }) => [channel, videos] as const) },
          { title: "Languages", entries: byCount(data.languages) },
        ]}
      />
      <ActivityCard jobs={data.recent_jobs} runs={data.runs} />
    </>
  );
}

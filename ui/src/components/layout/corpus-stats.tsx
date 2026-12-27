"use client";

import { Skeleton } from "@/components/ui/skeleton";
import { useAsync } from "@/hooks/use-async";
import { api } from "@/lib/api";
import { formatNumber } from "@/lib/format";

export function CorpusStats() {
  const stats = useAsync("stats", api.stats);

  if (!stats.data) return <Skeleton className="h-12 w-full" />;
  return (
    <dl className="grid grid-cols-2 gap-2 rounded-lg bg-sidebar-accent/60 p-2.5 text-xs">
      <div>
        <dt className="text-muted-foreground">Videos</dt>
        <dd className="text-sm font-semibold tabular-nums">{formatNumber(stats.data.videos)}</dd>
      </div>
      <div>
        <dt className="text-muted-foreground">Passages</dt>
        <dd className="text-sm font-semibold tabular-nums">{formatNumber(stats.data.chunks)}</dd>
      </div>
    </dl>
  );
}

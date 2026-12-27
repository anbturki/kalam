import { Clapperboard, FileText, Layers, Type, type LucideIcon } from "lucide-react";

import type { Overview } from "@/lib/api";
import { formatNumber } from "@/lib/format";

type Stat = { icon: LucideIcon; label: string; value: number; hint: string };

function stats(overview: Overview): Stat[] {
  return [
    { icon: FileText, label: "Transcripts", value: overview.transcripts, hint: `${overview.workflows} workflow${overview.workflows === 1 ? "" : "s"}` },
    { icon: Clapperboard, label: "Indexed", value: overview.videos, hint: `${formatNumber(overview.unindexed)} waiting` },
    { icon: Layers, label: "Passages", value: overview.chunks, hint: `${formatNumber(overview.embedded)} embedded` },
    { icon: Type, label: "Words", value: overview.words, hint: `${overview.languages ? Object.keys(overview.languages).length : 0} language(s)` },
  ];
}

export function StatStrip({ overview }: { overview: Overview }) {
  return (
    <dl className="grid shrink-0 grid-cols-2 divide-x divide-y overflow-hidden rounded-lg border bg-card sm:grid-cols-4 sm:divide-y-0">
      {stats(overview).map(({ icon: Icon, label, value, hint }) => (
        <div key={label} className="flex items-center gap-3 px-4 py-2.5">
          <Icon className="size-4 shrink-0 text-muted-foreground" />
          <div className="flex min-w-0 flex-col">
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="flex items-baseline gap-2">
              <span className="text-lg font-semibold tabular-nums leading-tight">{formatNumber(value)}</span>
              <span className="truncate text-xs text-muted-foreground">{hint}</span>
            </dd>
          </div>
        </div>
      ))}
    </dl>
  );
}

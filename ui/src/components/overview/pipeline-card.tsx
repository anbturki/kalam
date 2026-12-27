"use client";

import { ChevronRight, Database, Play, Sparkles } from "lucide-react";
import { useState } from "react";

import { PipelineDetail, type PipelineStage, type StageCounts } from "@/components/overview/pipeline-detail";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { api, type Overview } from "@/lib/api";
import { JOB_KIND } from "@/lib/constants";
import { formatNumber } from "@/lib/format";
import { cn } from "@/lib/utils";

type StageProps = {
  icon: typeof Database;
  title: string;
  done: number;
  total: number;
  waiting: number;
  action: () => Promise<unknown>;
  onOpen: () => void;
};

function Stage({ icon: Icon, title, done, total, waiting, action, onOpen }: StageProps) {
  const [starting, setStarting] = useState(false);
  const share = total === 0 ? 0 : (done / total) * 100;

  const start = async () => {
    setStarting(true);
    try {
      await action();
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="flex items-center gap-3">
      <button
        type="button"
        onClick={onOpen}
        className="group -m-1 flex min-w-0 flex-1 items-center gap-3 rounded-md p-1 text-left hover:bg-background/60"
      >
        <Icon className="size-4 shrink-0 text-primary" />
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <div className="flex items-center justify-between gap-2 text-xs">
            <span className="truncate font-medium">{title}</span>
            <span className="text-muted-foreground tabular-nums">
              {formatNumber(done)} / {formatNumber(total)}
            </span>
          </div>
          <div className="h-1.5 rounded-full bg-background">
            <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${share}%` }} />
          </div>
        </div>
        <ChevronRight className="size-4 shrink-0 text-muted-foreground group-hover:text-foreground" />
      </button>
      {waiting === 0 ? (
        <span className="w-14 text-right text-xs text-muted-foreground">Done</span>
      ) : (
        <Button size="xs" variant="outline" className="w-14" disabled={starting} onClick={() => void start()}>
          {starting ? <Spinner data-icon="inline-start" /> : <Play data-icon="inline-start" />}
          {formatNumber(waiting)}
        </Button>
      )}
    </div>
  );
}

export function PipelineCard({ overview, row = false, onChanged }: { overview: Overview; row?: boolean; onChanged?: () => void }) {
  const [open, setOpen] = useState<PipelineStage | null>(null);
  const startJob = (kind: PipelineStage) => () => api.startJob({ kind });
  const toEmbed = Math.max(0, overview.chunks - overview.embedded);
  const counts: Record<PipelineStage, StageCounts> = {
    index: { done: overview.videos, total: overview.transcripts, waiting: overview.unindexed },
    embed: { done: overview.embedded, total: overview.chunks, waiting: toEmbed },
  };

  return (
    <section className={cn("rounded-lg border bg-accent/40", row ? "grid gap-x-6 gap-y-2 px-4 py-2.5 sm:grid-cols-2" : "flex flex-col gap-3 p-4")}>
      {row ? null : <h2 className="text-xs font-medium text-muted-foreground">Pipeline</h2>}
      <Stage icon={Database} title="Indexed" {...counts.index} action={startJob(JOB_KIND.INDEX)} onOpen={() => setOpen(JOB_KIND.INDEX)} />
      <Stage icon={Sparkles} title={`Embedded ${overview.model}`} {...counts.embed} action={startJob(JOB_KIND.EMBED)} onOpen={() => setOpen(JOB_KIND.EMBED)} />
      <PipelineDetail
        stage={open}
        counts={open ? counts[open] : null}
        model={overview.model}
        onClose={() => setOpen(null)}
        onStarted={() => onChanged?.()}
      />
    </section>
  );
}

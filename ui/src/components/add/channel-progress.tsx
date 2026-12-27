"use client";

import { Clock, ExternalLink, Film, Hourglass } from "lucide-react";
import { useEffect, useState } from "react";

import { NowProcessing } from "@/components/add/now-processing";
import { OverviewBar } from "@/components/add/overview-bar";
import { VideoList } from "@/components/add/video-list";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Spinner } from "@/components/ui/spinner";
import { VIDEO_STATE, countStates, estimateRemainingSeconds, totalDuration, type Batch } from "@/lib/add-progress";
import { clock, formatNumber } from "@/lib/format";
import { hoursOf } from "@/lib/video";
import { textDir } from "@/lib/bidi";
import { httpUrl } from "@/lib/url";

const TICK_MS = 1000;

function useNow(running: boolean): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => setNow(Date.now()), TICK_MS);
    return () => clearInterval(timer);
  }, [running]);
  return now;
}

type ChannelProgressProps = { batch: Batch; startedAt: number | null; running: boolean };

export function ChannelProgress({ batch, startedAt, running }: ChannelProgressProps) {
  const now = useNow(running);
  if (!batch.listed) {
    return (
      <p className="flex items-center gap-2 text-sm text-muted-foreground">
        <Spinner />
        Listing the videos at {batch.url}
      </p>
    );
  }
  const counts = countStates(batch.rows);
  const total = batch.rows.length;
  const finished = total - counts.waiting - counts.active;
  const active = batch.rows.find((row) => row.state === VIDEO_STATE.ACTIVE);
  const remaining = estimateRemainingSeconds(batch.rows);
  const elapsed = startedAt ? Math.max(0, (now - startedAt) / 1000) : 0;
  const name = batch.channel || batch.title || batch.url;
  const hours = hoursOf(totalDuration(batch.rows));

  return (
    <div className="flex flex-col gap-5">
      <div className="flex items-center gap-3">
        <span className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-primary text-xl font-semibold text-primary-foreground" aria-hidden>
          {name.slice(0, 1).toUpperCase()}
        </span>
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <div className="flex items-center gap-2">
            <h3 className="truncate text-lg font-semibold" dir={textDir(name)}>
              {name}
            </h3>
            {httpUrl(batch.url) ? (
              <a href={httpUrl(batch.url) ?? undefined} target="_blank" rel="noreferrer" aria-label="Open on YouTube" className="text-muted-foreground hover:text-foreground">
                <ExternalLink className="size-4" />
              </a>
            ) : null}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {batch.handle ? <Badge variant="secondary">{batch.handle}</Badge> : null}
            <Badge variant="outline">
              <Film data-icon="inline-start" />
              {formatNumber(total)} videos
            </Badge>
            {hours >= 1 ? (
              <Badge variant="outline">
                <Clock data-icon="inline-start" />
                {formatNumber(Math.round(hours))} h of speech
              </Badge>
            ) : null}
          </div>
        </div>
        <div className="hidden text-right sm:block">
          <div className="text-2xl font-semibold tabular-nums">{total === 0 ? 0 : Math.round((finished / total) * 100)}%</div>
          <div className="text-xs text-muted-foreground tabular-nums">
            {formatNumber(finished)} of {formatNumber(total)}
          </div>
        </div>
      </div>
      <div className="flex flex-col gap-2">
        <Progress value={total === 0 ? 0 : (finished / total) * 100} />
        {running ? (
          <div className="flex flex-wrap justify-between gap-2 text-xs text-muted-foreground tabular-nums">
            <span>Elapsed {clock(elapsed)}</span>
            {remaining !== null ? (
              <span className="flex items-center gap-1">
                <Hourglass className="size-3" />
                About {clock(remaining)} left (estimate)
              </span>
            ) : null}
          </div>
        ) : null}
      </div>
      {active ? <NowProcessing row={active} /> : null}
      <OverviewBar counts={counts} total={total} />
      <VideoList rows={batch.rows} />
    </div>
  );
}

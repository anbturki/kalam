"use client";

import { Check, TriangleAlert } from "lucide-react";
import { useMemo } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Spinner } from "@/components/ui/spinner";
import { Card, CardContent } from "@/components/ui/card";
import { JobWaiting } from "@/components/jobs/job-waiting";
import { StageProgress, isProgressEvent } from "@/components/jobs/stage-progress";
import { useJob } from "@/hooks/use-job";
import { usePoll } from "@/hooks/use-poll";
import { api, type JobEvent } from "@/lib/api";
import { JOB_EVENT, JOB_STATUS } from "@/lib/constants";
import { formatNumber } from "@/lib/format";

import { ChannelProgress } from "@/components/add/channel-progress";
import { buildBatches, isFinished, type Batch } from "@/lib/add-progress";
import { textDir } from "@/lib/bidi";
import { ScoresTable } from "@/components/eval/scores-table";

const RECORD_POLL_MS = 3000;
const STATE_LABEL: Record<string, string> = {
  queued: "Queued",
  running: "Working",
  done: "Done",
  failed: "Failed",
  cancelled: "Cancelled",
};

function EventLine({ event }: { event: JobEvent }) {
  switch (event.event) {
    case JOB_EVENT.VIDEO:
      return (
        <div className="flex items-center gap-2 text-sm">
          <Badge variant="outline">{event.outcome}</Badge>
          {event.source ? <Badge variant="secondary">{event.source}</Badge> : null}
          <span className="truncate" dir={textDir(event.title)}>
            {event.title}
          </span>
          {event.error ? <span className="truncate text-destructive">{event.error}</span> : null}
        </div>
      );
    case JOB_EVENT.INDEXED:
      return (
        <p className="flex items-center gap-2 text-sm">
          <Check className="size-4 text-success" />
          Indexed {formatNumber(event.transcripts)} transcripts
        </p>
      );
    case JOB_EVENT.EMBEDDED:
      return (
        <p className="flex items-center gap-2 text-sm">
          <Check className="size-4 text-success" />
          Embedded {formatNumber(event.chunks)} new chunks with {event.model} in {event.seconds}s
        </p>
      );
    case JOB_EVENT.SCORES:
      return <ScoresTable label={event.label} queries={event.queries} rows={event.rows} />;
    case JOB_EVENT.ERROR:
      return (
        <Alert variant="destructive">
          <TriangleAlert />
          <AlertDescription>{event.message}</AlertDescription>
        </Alert>
      );
    default:
      return null;
  }
}

function followUpStage(events: JobEvent[], batches: Batch[]): string | null {
  const downloading = batches.some((batch) => !batch.listed || batch.rows.some((row) => !isFinished(row.state)));
  if (downloading || batches.length === 0) return null;
  const has = (kind: string) => events.some((event) => event.event === kind);
  if (!has(JOB_EVENT.INDEXED)) return has(JOB_EVENT.INDEXING) ? null : "Indexing new transcripts ...";
  if (!has(JOB_EVENT.EMBEDDED)) return has(JOB_EVENT.EMBEDDING) ? null : "Embedding new chunks ...";
  return null;
}

function isChannelEvent(event: JobEvent, listsChannels: boolean): boolean {
  return (
    event.event === JOB_EVENT.LISTING ||
    event.event === JOB_EVENT.LISTED ||
    event.event === JOB_EVENT.FETCHING ||
    (listsChannels && event.event === JOB_EVENT.VIDEO)
  );
}

export function JobPanel({ jobId }: { jobId: string }) {
  const { events, status } = useJob(jobId);
  const record = usePoll(`job:${jobId}`, () => api.job(jobId), RECORD_POLL_MS);
  const state = record.data?.status ?? status;
  const running = state === JOB_STATUS.QUEUED || state === JOB_STATUS.RUNNING;
  const failed = state === JOB_STATUS.FAILED;
  const hasErrorEvent = events.some((event) => event.event === JOB_EVENT.ERROR);
  const batches = useMemo(() => buildBatches(events), [events]);
  const listsChannels = batches.length > 0;
  const others = useMemo(
    () => events.filter((event) => !isChannelEvent(event, listsChannels) && !isProgressEvent(event)),
    [events, listsChannels],
  );
  const followUp = followUpStage(events, batches);
  const startedAt = record.data?.started_at ? Date.parse(record.data.started_at) : null;

  return (
    <Card className="shrink-0">
      <CardContent className="flex flex-col gap-4">
        <div>
          <Badge variant={failed ? "destructive" : "secondary"}>
            {running ? <Spinner data-icon="inline-start" /> : failed ? <TriangleAlert data-icon="inline-start" /> : <Check data-icon="inline-start" />}
            {STATE_LABEL[state] ?? state}
          </Badge>
        </div>
        {running && events.length === 0 && record.data ? <JobWaiting job={record.data} /> : null}
        {!running && failed && record.data?.error && !hasErrorEvent ? (
          <Alert variant="destructive">
            <TriangleAlert />
            <AlertDescription>{record.data.error}</AlertDescription>
          </Alert>
        ) : null}
        {!running && events.length === 0 && record.data?.events ? (
          <p className="flex items-center gap-2 text-sm text-muted-foreground">
            <Spinner />
            Loading the {formatNumber(record.data.events)} recorded steps ...
          </p>
        ) : null}
        {batches.map((batch, index) => (
          <ChannelProgress key={`${batch.url}-${index}`} batch={batch} startedAt={startedAt} running={running} />
        ))}
        {running && followUp ? (
          <p className="flex items-center gap-2 text-sm text-muted-foreground">
            <Spinner />
            {followUp}
          </p>
        ) : null}
        {running ? <StageProgress events={events} /> : null}
        <div className="flex flex-col gap-1.5">
          {others.map((event, index) => (
            <EventLine key={index} event={event} />
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

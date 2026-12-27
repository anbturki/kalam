"use client";

import Link from "next/link";
import { ExternalLink, Play } from "lucide-react";
import { useState } from "react";

import { JobPanel } from "@/components/jobs/job-panel";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Spinner } from "@/components/ui/spinner";
import { useAsync } from "@/hooks/use-async";
import { api, type Job, type Video } from "@/lib/api";
import { JOB_KIND, type JobKind } from "@/lib/constants";
import { formatNumber } from "@/lib/format";
import { KIND_LABEL } from "@/lib/jobs";
import { textDir } from "@/lib/bidi";

export type PipelineStage = typeof JOB_KIND.INDEX | typeof JOB_KIND.EMBED;

export type StageCounts = { done: number; total: number; waiting: number };

type StageInfo = {
  title: string;
  summary: string;
  unit: string;
  steps: readonly string[];
  unlocks: string;
  runBy: readonly JobKind[];
};

const STAGE_INFO: Record<PipelineStage, StageInfo> = {
  index: {
    title: "Indexed",
    summary: "Turns each stored transcript into timed passages that keyword search can find.",
    unit: "transcripts",
    steps: [
      "Loads every stored transcript that has no passages yet.",
      "Cuts it into passages of 15 to 40 words, ending at a sentence when it can, and keeps each passage's start and end time.",
      "Saves the passages with an Arabic full-text index, replacing any old passages for that video.",
    ],
    unlocks: "Keyword search, passage counts in the library, and the input for Embed.",
    runBy: ["index", "sync", "import"],
  },
  embed: {
    title: "Embedded",
    summary: "Gives every passage a meaning vector so search can match by meaning, not only by words.",
    unit: "passages",
    steps: [
      "Finds indexed passages that have no vector for this model yet.",
      "Sends them 256 at a time to the bge-m3 model on Cloudflare Workers AI.",
      "Stores each vector next to its passage in a nearest-neighbour index.",
    ],
    unlocks: "Meaning and hybrid search, and similar passages on a video page.",
    runBy: ["embed", "sync", "import"],
  },
};

function latestRun(jobs: Job[], kinds: readonly JobKind[]): Job | null {
  const matching = jobs.filter((job) => kinds.includes(job.kind));
  matching.sort((a, b) => b.created_at.localeCompare(a.created_at));
  return matching[0] ?? null;
}

function WaitingVideos({ videos }: { videos: Video[] }) {
  if (videos.length === 0) return null;
  return (
    <section className="flex flex-col gap-1.5">
      <h3 className="text-xs font-medium text-muted-foreground">Waiting ({formatNumber(videos.length)})</h3>
      <ul className="flex flex-col divide-y rounded-lg border">
        {videos.map((video) => (
          <li key={video.video_id} className="px-3 py-1.5">
            <Link href={`/videos/${encodeURIComponent(video.video_id)}`} className="line-clamp-1 text-sm hover:text-primary" dir={textDir(video.title)}>
              {video.title}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

type PipelineDetailProps = {
  stage: PipelineStage | null;
  counts: StageCounts | null;
  model: string;
  onClose: () => void;
  onStarted: () => void;
};

export function PipelineDetail({ stage, counts, model, onClose, onStarted }: PipelineDetailProps) {
  return (
    <Sheet open={stage !== null} onOpenChange={(open) => (open ? null : onClose())}>
      <SheetContent className="sm:max-w-lg">
        {stage && counts ? <StageBody stage={stage} counts={counts} model={model} onStarted={onStarted} /> : null}
      </SheetContent>
    </Sheet>
  );
}

function StageBody({ stage, counts, model, onStarted }: { stage: PipelineStage; counts: StageCounts; model: string; onStarted: () => void }) {
  const info = STAGE_INFO[stage];
  const jobs = useAsync("jobs", api.jobs);
  const videos = useAsync("videos", api.videos);
  const [starting, setStarting] = useState(false);
  const run = latestRun(jobs.data ?? [], info.runBy);
  const unindexed = stage === JOB_KIND.INDEX ? (videos.data ?? []).filter((video) => !video.indexed) : [];
  const share = counts.total === 0 ? 0 : (counts.done / counts.total) * 100;

  const start = async () => {
    setStarting(true);
    try {
      await api.startJob({ kind: stage });
      await jobs.reload();
      onStarted();
    } finally {
      setStarting(false);
    }
  };

  return (
    <>
      <SheetHeader>
        <SheetTitle>
          {info.title}
          {stage === JOB_KIND.EMBED ? <span className="font-normal text-muted-foreground"> {model}</span> : null}
        </SheetTitle>
        <SheetDescription>{info.summary}</SheetDescription>
      </SheetHeader>
      <div className="flex min-h-0 flex-1 flex-col gap-5 overflow-auto px-4">
        <section className="flex flex-col gap-1.5">
          <div className="flex items-baseline justify-between text-sm tabular-nums">
            <span>
              {formatNumber(counts.done)} / {formatNumber(counts.total)} {info.unit}
            </span>
            <span className="text-muted-foreground">{formatNumber(counts.waiting)} waiting</span>
          </div>
          <Progress value={share} />
        </section>
        <section className="flex flex-col gap-1.5">
          <h3 className="text-xs font-medium text-muted-foreground">How it works</h3>
          <ol className="flex list-decimal flex-col gap-1 pl-5 text-sm">
            {info.steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
          <p className="text-sm text-muted-foreground">Unlocks: {info.unlocks}</p>
          <p className="text-sm text-muted-foreground">
            Runs from: {info.runBy.map((kind) => KIND_LABEL[kind]).join(", ")}. Adding videos alone does not run it.
          </p>
        </section>
        <section className="flex flex-col gap-1.5">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-medium text-muted-foreground">
              Latest run{run ? ` - ${KIND_LABEL[run.kind]}, ${new Date(run.created_at).toLocaleString()}` : ""}
            </h3>
            {run ? (
              <Link href={`/jobs/${run.id}`} className="flex items-center gap-1 text-xs text-primary hover:underline">
                Open job <ExternalLink className="size-3" />
              </Link>
            ) : null}
          </div>
          {jobs.loading ? <Spinner /> : null}
          {run ? <JobPanel key={run.id} jobId={run.id} /> : null}
          {jobs.data && !run ? <p className="text-sm text-muted-foreground">Not run yet.</p> : null}
        </section>
        <WaitingVideos videos={unindexed} />
      </div>
      <SheetFooter>
        <Button disabled={starting || counts.waiting === 0} onClick={() => void start()}>
          {starting ? <Spinner data-icon="inline-start" /> : <Play data-icon="inline-start" />}
          {counts.waiting === 0 ? "Nothing waiting" : `Run ${KIND_LABEL[stage]} on ${formatNumber(counts.waiting)} ${info.unit}`}
        </Button>
      </SheetFooter>
    </>
  );
}

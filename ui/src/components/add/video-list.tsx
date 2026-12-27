"use client";

import { Check, CircleDashed, Clock, MinusCircle, TriangleAlert } from "lucide-react";
import { useState } from "react";

import { StepTrack, stageText, stepText } from "@/components/add/stage-steps";
import { Segmented } from "@/components/shared/segmented";
import { VideoThumb } from "@/components/shared/video-thumb";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { VIDEO_STATE, isFinished, type VideoRow, type VideoState } from "@/lib/add-progress";
import { clock } from "@/lib/format";
import { textDir } from "@/lib/bidi";

const PAGE = 30;
const FILTER = { ALL: "all", WAITING: "waiting", DONE: "finished", PROBLEMS: "problems" } as const;
type Filter = (typeof FILTER)[keyof typeof FILTER];

const FILTER_LABEL: Record<Filter, string> = { all: "All", waiting: "Waiting", finished: "Finished", problems: "Problems" };

const MATCH: Record<Filter, (row: VideoRow) => boolean> = {
  all: () => true,
  waiting: (row) => row.state === VIDEO_STATE.WAITING || row.state === VIDEO_STATE.ACTIVE,
  finished: (row) =>
    row.state === VIDEO_STATE.STORED || row.state === VIDEO_STATE.SKIPPED || row.state === VIDEO_STATE.UNAVAILABLE,
  problems: (row) => row.state === VIDEO_STATE.FAILED || row.state === VIDEO_STATE.NO_CAPTIONS,
};

const STATE_LABEL: Record<VideoState, string> = {
  waiting: "Waiting",
  active: "In progress",
  stored: "Added",
  skipped: "Already had",
  "no-captions": "No captions",
  unavailable: "Unavailable",
  failed: "Failed",
};

function StateBadge({ row }: { row: VideoRow }) {
  const { state } = row;
  switch (state) {
    case VIDEO_STATE.ACTIVE:
      return (
        <Badge className="tabular-nums">
          <Spinner data-icon="inline-start" />
          {stepText(row)}
        </Badge>
      );
    case VIDEO_STATE.STORED:
      return (
        <Badge variant="secondary" className="text-success">
          <Check data-icon="inline-start" />
          {STATE_LABEL[state]}
        </Badge>
      );
    case VIDEO_STATE.SKIPPED:
      return (
        <Badge variant="outline">
          <MinusCircle data-icon="inline-start" />
          {STATE_LABEL[state]}
        </Badge>
      );
    case VIDEO_STATE.UNAVAILABLE:
      return (
        <Badge variant="outline" className="text-muted-foreground">
          <CircleDashed data-icon="inline-start" />
          {STATE_LABEL[state]}
        </Badge>
      );
    case VIDEO_STATE.NO_CAPTIONS:
      return (
        <Badge variant="secondary" className="text-warning">
          <CircleDashed data-icon="inline-start" />
          {STATE_LABEL[state]}
        </Badge>
      );
    case VIDEO_STATE.FAILED:
      return (
        <Badge variant="destructive">
          <TriangleAlert data-icon="inline-start" />
          {STATE_LABEL[state]}
        </Badge>
      );
    default:
      return (
        <Badge variant="outline" className="text-muted-foreground">
          <Clock data-icon="inline-start" />
          {STATE_LABEL[state]}
        </Badge>
      );
  }
}

function Row({ row, position }: { row: VideoRow; position: number }) {
  return (
    <li className="flex items-center gap-3 py-2">
      <span className="w-8 shrink-0 text-right text-xs text-muted-foreground tabular-nums">{position}</span>
      <VideoThumb videoId={row.id} title={row.title} className="w-20 rounded-md" />
      <div className="flex min-w-0 flex-1 flex-col">
        <span className="truncate text-sm" dir={textDir(row.title)}>
          {row.title}
        </span>
        {row.state === VIDEO_STATE.ACTIVE ? (
          <div className="flex items-center gap-2">
            <StepTrack row={row} className="w-28 shrink-0" />
            <span className="truncate text-xs text-primary tabular-nums">{stageText(row)}</span>
          </div>
        ) : null}
        {row.error ? <span className="truncate text-xs text-destructive">{row.error}</span> : null}
      </div>
      {row.duration ? <span className="hidden text-xs text-muted-foreground tabular-nums sm:block">{clock(row.duration)}</span> : null}
      <StateBadge row={row} />
    </li>
  );
}

export function VideoList({ rows }: { rows: VideoRow[] }) {
  const [filter, setFilter] = useState<Filter>(FILTER.ALL);
  const [visible, setVisible] = useState(PAGE);
  const [anchor, setAnchor] = useState<number | null>(null);
  const matching = rows.map((row, index) => ({ row, position: index + 1 })).filter(({ row }) => MATCH[filter](row));
  if (anchor === null && matching.length > 0) {
    const firstOpen = matching.findIndex(({ row }) => !isFinished(row.state));
    setAnchor(filter === FILTER.ALL && firstOpen > 3 ? firstOpen - 3 : 0);
  }
  const start = anchor ?? 0;
  const shown = matching.slice(start, start + visible);
  const left = matching.length - start - visible;

  return (
    <div className="flex flex-col gap-2">
      <Segmented
        label="Show videos"
        value={filter}
        options={Object.values(FILTER).map((value) => ({ value, label: FILTER_LABEL[value] }))}
        onChange={(value) => {
          setFilter(value);
          setAnchor(null);
        }}
      />
      <ul className="flex flex-col divide-y">
        {shown.map(({ row, position }) => (
          <Row key={row.id} row={row} position={position} />
        ))}
      </ul>
      {left > 0 ? (
        <Button variant="ghost" size="sm" onClick={() => setVisible((current) => current + PAGE)}>
          Show {Math.min(left, PAGE)} more ({left} left)
        </Button>
      ) : null}
      {matching.length === 0 ? <p className="py-4 text-center text-sm text-muted-foreground">Nothing here yet.</p> : null}
    </div>
  );
}

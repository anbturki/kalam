import { Progress, ProgressLabel, ProgressValue } from "@/components/ui/progress";
import type { JobEvent } from "@/lib/api";
import { JOB_EVENT } from "@/lib/constants";
import { formatNumber } from "@/lib/format";

const TRACKED = [
  { running: JOB_EVENT.INDEXING, finished: JOB_EVENT.INDEXED, label: "Indexing", unit: "transcripts" },
  { running: JOB_EVENT.EMBEDDING, finished: JOB_EVENT.EMBEDDED, label: "Embedding", unit: "passages" },
] as const;

const PROGRESS_EVENTS: readonly string[] = TRACKED.map((stage) => stage.running);

export function isProgressEvent(event: JobEvent): boolean {
  return PROGRESS_EVENTS.includes(event.event);
}

type Counted = { label: string; unit: string; done: number; total: number };

function openStages(events: JobEvent[]): Counted[] {
  const open: Counted[] = [];
  for (const stage of TRACKED) {
    const finished = events.some((event) => event.event === stage.finished);
    const latest = events.findLast((event) => event.event === stage.running);
    if (finished || !latest || !("done" in latest)) continue;
    open.push({ label: stage.label, unit: stage.unit, done: latest.done, total: latest.total });
  }
  return open;
}

export function StageProgress({ events }: { events: JobEvent[] }) {
  return openStages(events).map((stage) => (
    <Progress key={stage.label} value={stage.total === 0 ? null : (stage.done / stage.total) * 100} className="gap-1.5">
      <ProgressLabel className="text-sm">{stage.label}</ProgressLabel>
      <ProgressValue>
        {() => `${formatNumber(stage.done)} / ${formatNumber(stage.total)} ${stage.unit}`}
      </ProgressValue>
    </Progress>
  ));
}

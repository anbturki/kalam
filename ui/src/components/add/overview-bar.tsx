import { VIDEO_STATE, type Counts, type VideoState } from "@/lib/add-progress";
import { cn } from "@/lib/utils";

const SEGMENTS: ReadonlyArray<{ state: VideoState; label: string; tone: string }> = [
  { state: VIDEO_STATE.STORED, label: "Added", tone: "bg-success" },
  { state: VIDEO_STATE.SKIPPED, label: "Already had", tone: "bg-muted-foreground/40" },
  { state: VIDEO_STATE.NO_CAPTIONS, label: "No captions", tone: "bg-warning" },
  { state: VIDEO_STATE.UNAVAILABLE, label: "Members only / unavailable", tone: "bg-muted-foreground/20" },
  { state: VIDEO_STATE.FAILED, label: "Failed", tone: "bg-destructive" },
  { state: VIDEO_STATE.ACTIVE, label: "In progress", tone: "bg-primary animate-pulse" },
  { state: VIDEO_STATE.WAITING, label: "Waiting", tone: "bg-muted" },
];

export function OverviewBar({ counts, total }: { counts: Counts; total: number }) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex h-3 w-full overflow-hidden rounded-full bg-muted" role="img" aria-label="Progress by outcome">
        {SEGMENTS.map(({ state, label, tone }) =>
          counts[state] > 0 ? (
            <div key={state} title={`${label}: ${counts[state]}`} className={cn("h-full transition-all duration-500", tone)} style={{ width: `${(counts[state] / total) * 100}%` }} />
          ) : null,
        )}
      </div>
      <ul className="flex flex-wrap gap-x-5 gap-y-1.5 text-sm">
        {SEGMENTS.map(({ state, label, tone }) => (
          <li key={state} className="flex items-center gap-2">
            <span className={cn("size-2.5 rounded-full", tone)} />
            <span className="font-medium tabular-nums">{counts[state].toLocaleString("en-US")}</span>
            <span className="text-muted-foreground">{label}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

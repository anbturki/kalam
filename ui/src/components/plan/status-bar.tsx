import { EPISODE_STATUSES, STATUS_LABEL, type EpisodeStatus } from "@/lib/plan";
import { cn } from "@/lib/utils";

export const STATUS_COLOR: Record<EpisodeStatus, string> = {
  idea: "bg-muted-foreground/25",
  outlined: "bg-primary/35",
  scripted: "bg-primary/60",
  recorded: "bg-primary",
  published: "bg-success",
};

type StatusBarProps = { progress: Record<EpisodeStatus, number>; legend?: boolean };

export function StatusBar({ progress, legend = false }: StatusBarProps) {
  const total = EPISODE_STATUSES.reduce((sum, status) => sum + progress[status], 0);
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex h-2 overflow-hidden rounded-full bg-muted" role="img" aria-label={`${total} episodes`}>
        {EPISODE_STATUSES.map((status) =>
          progress[status] === 0 ? null : (
            <span key={status} className={cn("h-full", STATUS_COLOR[status])} style={{ width: `${(progress[status] / total) * 100}%` }} />
          ),
        )}
      </div>
      {legend ? (
        <ul className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-muted-foreground">
          {EPISODE_STATUSES.map((status) => (
            <li key={status} className="flex items-center gap-1.5">
              <span className={cn("size-2 rounded-full", STATUS_COLOR[status])} />
              {STATUS_LABEL[status]} <span className="tabular-nums">{progress[status]}</span>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}

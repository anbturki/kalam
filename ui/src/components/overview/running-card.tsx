import Link from "next/link";

import { StatusBadge } from "@/components/jobs/status-badge";
import type { Job } from "@/lib/api";
import { formatNumber } from "@/lib/format";
import { KIND_LABEL, percent } from "@/lib/jobs";
import { textDir } from "@/lib/bidi";

const VISIBLE = 3;

export function RunningCard({ jobs }: { jobs: Job[] }) {
  const shown = jobs.slice(0, VISIBLE);
  const hidden = jobs.length - shown.length;

  return (
    <section className="flex flex-col gap-2 rounded-lg border border-l-4 border-l-primary bg-card p-4">
      <h2 className="flex items-center justify-between text-xs font-medium text-muted-foreground">
        Running now
        <span className="tabular-nums">{jobs.length}</span>
      </h2>
      {jobs.length === 0 ? <p className="text-sm text-muted-foreground">Nothing is running.</p> : null}
      <ul className="flex flex-col gap-2">
        {shown.map((job) => {
          const share = percent(job);
          const { done = 0, total = 0 } = job.progress;
          return (
            <li key={job.id} className="flex items-center gap-2">
              <Link href={`/jobs/${job.id}`} className="min-w-0 flex-1 truncate text-sm hover:text-primary" dir={textDir(job.title)}>
                {job.title}
              </Link>
              <span className="text-xs text-muted-foreground tabular-nums">
                {share === null ? KIND_LABEL[job.kind] : `${formatNumber(done)} / ${formatNumber(total)}`}
              </span>
              <StatusBadge status={job.status} />
            </li>
          );
        })}
      </ul>
      {hidden > 0 ? (
        <Link href="/jobs" className="text-xs text-muted-foreground hover:text-foreground">
          and {hidden} more
        </Link>
      ) : null}
    </section>
  );
}

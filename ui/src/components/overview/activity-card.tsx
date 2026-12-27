import { History, Workflow } from "lucide-react";
import Link from "next/link";

import { StatusBadge } from "@/components/jobs/status-badge";
import type { Job, RunRecord } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { KIND_LABEL } from "@/lib/jobs";
import { firstInput, runStatus } from "@/lib/workflows";
import { textDir } from "@/lib/bidi";

const JOBS_SHOWN = 5;
const RUNS_SHOWN = 4;

type RowProps = { href: string; label: string; meta: string; status: Parameters<typeof StatusBadge>[0]["status"] };

function Row({ href, label, meta, status }: RowProps) {
  return (
    <li className="flex items-center gap-2 px-4 py-1.5">
      <Link href={href} className="min-w-0 flex-1 truncate text-sm hover:text-primary" dir={textDir(label)}>
        {label}
      </Link>
      <span className="text-xs text-muted-foreground">{meta}</span>
      <StatusBadge status={status} />
    </li>
  );
}

function Header({ icon: Icon, title, href }: { icon: typeof History; title: string; href: string }) {
  return (
    <div className="flex items-center justify-between border-b bg-muted/50 px-4 py-1.5">
      <h2 className="flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
        <Icon className="size-3.5" />
        {title}
      </h2>
      <Link href={href} className="text-xs text-muted-foreground hover:text-foreground">
        All
      </Link>
    </div>
  );
}

export function ActivityCard({ jobs, runs }: { jobs: Job[]; runs: RunRecord[] }) {
  return (
    <section className="grid overflow-hidden rounded-lg border bg-card lg:grid-cols-2 lg:divide-x">
      <div className="flex flex-col">
        <Header icon={History} title="Recent jobs" href="/jobs" />
        <ul className="flex flex-col py-1">
          {jobs.slice(0, JOBS_SHOWN).map((job) => (
            <Row key={job.id} href={`/jobs/${job.id}`} label={job.title} meta={`${KIND_LABEL[job.kind]} · ${timeAgo(job.created_at)}`} status={job.status} />
          ))}
          {jobs.length === 0 ? <li className="px-4 py-1.5 text-sm text-muted-foreground">No finished jobs.</li> : null}
        </ul>
      </div>
      <div className="flex flex-col">
        <Header icon={Workflow} title="Workflow runs" href="/workflows" />
        <ul className="flex flex-col py-1">
          {runs.slice(0, RUNS_SHOWN).map((run) => (
            <Row key={run.id} href={`/workflows/${run.workflow}/runs/${run.id}`} label={firstInput(run) || run.workflow} meta={timeAgo(run.created_at)} status={runStatus(run)} />
          ))}
          {runs.length === 0 ? <li className="px-4 py-1.5 text-sm text-muted-foreground">No runs yet.</li> : null}
        </ul>
      </div>
    </section>
  );
}

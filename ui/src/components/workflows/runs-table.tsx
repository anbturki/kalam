"use client";

import { History } from "lucide-react";
import Link from "next/link";
import { useCallback } from "react";

import { StatusBadge } from "@/components/jobs/status-badge";
import { EmptyState } from "@/components/layout/empty-state";
import { Pager } from "@/components/shared/pager";
import { StepStrip } from "@/components/workflows/step-strip";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useAsync } from "@/hooks/use-async";
import { usePagination } from "@/hooks/use-pagination";
import { api } from "@/lib/api";
import { RUN_PAGE_SIZES, RUN_HISTORY_LIMIT } from "@/lib/constants";
import { duration, timeAgo } from "@/lib/format";
import { firstInput, runSeconds, runStatus } from "@/lib/workflows";
import { textDir } from "@/lib/bidi";

export function RunsTable({ workflow, stepTotal }: { workflow: string; stepTotal: number }) {
  const load = useCallback(() => api.runs(workflow, RUN_HISTORY_LIMIT), [workflow]);
  const runs = useAsync(`runs:${workflow}`, load);
  const records = runs.data ?? [];
  const paging = usePagination(records.length, RUN_PAGE_SIZES[0]);

  if (runs.error) return <p className="text-sm text-destructive">{runs.error}</p>;
  if (runs.data === null) return <Skeleton className="h-48 w-full rounded-xl" />;
  if (records.length === 0) {
    return <EmptyState icon={History} title="No runs yet" description="Start one from the Run tab and it will be listed here." />;
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="rounded-xl border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-28">Status</TableHead>
              <TableHead>Input</TableHead>
              <TableHead className="w-44">Steps</TableHead>
              <TableHead className="w-20 text-right">Took</TableHead>
              <TableHead className="w-28 text-right">Started</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {paging.slice(records).map((record) => (
              <TableRow key={record.id}>
                <TableCell>
                  <StatusBadge status={runStatus(record)} />
                </TableCell>
                <TableCell className="max-w-0">
                  <Link href={`/workflows/${workflow}/runs/${record.id}`} className="block truncate hover:text-primary" dir={textDir(firstInput(record) || record.id)}>
                    {firstInput(record) || record.id}
                  </Link>
                </TableCell>
                <TableCell>
                  <StepStrip steps={record.steps} total={stepTotal} />
                </TableCell>
                <TableCell className="text-right tabular-nums text-muted-foreground">{duration(runSeconds(record))}</TableCell>
                <TableCell className="text-right text-muted-foreground">{timeAgo(record.created_at)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <Pager
        page={paging.page}
        pageCount={paging.pageCount}
        pageSize={paging.pageSize}
        sizes={RUN_PAGE_SIZES}
        from={paging.from}
        to={paging.to}
        total={records.length}
        onPage={paging.setPage}
        onPageSize={paging.setPageSize}
      />
    </div>
  );
}

"use client";

import type { MouseEvent } from "react";

import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { pageWindow } from "@/hooks/use-pagination";
import { formatNumber } from "@/lib/format";
import { cn } from "@/lib/utils";

type PagerProps = {
  page: number;
  pageCount: number;
  pageSize: number;
  sizes: readonly number[];
  from: number;
  to: number;
  total: number;
  onPage: (page: number) => void;
  onPageSize: (size: number) => void;
};

export function Pager({ page, pageCount, pageSize, sizes, from, to, total, onPage, onPageSize }: PagerProps) {
  const go = (target: number) => (event: MouseEvent) => {
    event.preventDefault();
    onPage(target);
  };
  const atStart = page <= 1;
  const atEnd = page >= pageCount;

  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div className="flex items-center gap-3 text-sm text-muted-foreground">
        <span className="tabular-nums">
          {formatNumber(from)} to {formatNumber(to)} of {formatNumber(total)}
        </span>
        <Select value={String(pageSize)} onValueChange={(value) => onPageSize(Number(value))}>
          <SelectTrigger size="sm" className="w-36" aria-label="Rows per page">
            <SelectValue>{(value: string) => `${value} per page`}</SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectGroup>
              {sizes.map((size) => (
                <SelectItem key={size} value={String(size)}>
                  {size} per page
                </SelectItem>
              ))}
            </SelectGroup>
          </SelectContent>
        </Select>
      </div>
      <Pagination className="mx-0 w-auto">
        <PaginationContent>
          <PaginationItem>
            <PaginationPrevious href="#" text="Previous" onClick={go(page - 1)} className={cn(atStart && "pointer-events-none opacity-50")} aria-disabled={atStart} />
          </PaginationItem>
          {pageWindow(page, pageCount).map((entry, index) =>
            entry === "gap" ? (
              <PaginationItem key={`gap-${index}`}>
                <PaginationEllipsis />
              </PaginationItem>
            ) : (
              <PaginationItem key={entry}>
                <PaginationLink href="#" isActive={entry === page} onClick={go(entry)}>
                  {entry}
                </PaginationLink>
              </PaginationItem>
            ),
          )}
          <PaginationItem>
            <PaginationNext href="#" text="Next" onClick={go(page + 1)} className={cn(atEnd && "pointer-events-none opacity-50")} aria-disabled={atEnd} />
          </PaginationItem>
        </PaginationContent>
      </Pagination>
    </div>
  );
}

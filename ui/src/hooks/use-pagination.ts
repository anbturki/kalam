"use client";

import { useState } from "react";

type Pagination = {
  page: number;
  pageSize: number;
  pageCount: number;
  from: number;
  to: number;
  setPage: (page: number) => void;
  setPageSize: (size: number) => void;
  slice: <T>(items: readonly T[]) => T[];
};

export function usePagination(total: number, initialSize: number, initialPage = 1): Pagination {
  const [pageSize, setSize] = useState(initialSize);
  const [requested, setRequested] = useState(initialPage);
  const pageCount = Math.max(1, Math.ceil(total / pageSize));
  const page = Math.min(Math.max(1, requested), pageCount);
  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(total, page * pageSize);

  return {
    page,
    pageSize,
    pageCount,
    from,
    to,
    setPage: setRequested,
    setPageSize: (size) => {
      setSize(size);
      setRequested(1);
    },
    slice: (items) => items.slice((page - 1) * pageSize, page * pageSize),
  };
}

export function pageWindow(page: number, pageCount: number): (number | "gap")[] {
  const wanted = new Set([1, pageCount, page - 1, page, page + 1]);
  const pages = [...wanted].filter((value) => value >= 1 && value <= pageCount).sort((a, b) => a - b);
  const result: (number | "gap")[] = [];
  for (const value of pages) {
    const previous = result[result.length - 1];
    if (typeof previous === "number" && value - previous > 1) result.push("gap");
    result.push(value);
  }
  return result;
}

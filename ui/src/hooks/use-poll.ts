"use client";

import useSWR from "swr";

type PollState<T> = { data: T | null; error: string | null };

export function usePoll<T>(key: string, load: () => Promise<T>, everyMs: number): PollState<T> {
  const { data, error } = useSWR<T, Error>(key, load, { refreshInterval: everyMs });
  return { data: data ?? null, error: error ? error.message : null };
}

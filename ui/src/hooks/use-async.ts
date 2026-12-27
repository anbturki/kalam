"use client";

import useSWR from "swr";

type AsyncState<T> = { data: T | null; error: string | null; loading: boolean; reload: () => Promise<unknown> };

export function useAsync<T>(key: string, load: () => Promise<T>): AsyncState<T> {
  const { data, error, isLoading, mutate } = useSWR<T, Error>(key, load);
  return {
    data: data ?? null,
    error: error ? error.message : null,
    loading: isLoading,
    reload: () => mutate(),
  };
}

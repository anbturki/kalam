"use client";

import { useEffect, useRef, useState } from "react";

import { api, jobEventsUrl, type JobEvent, type JobSnapshot } from "@/lib/api";
import { JOB_EVENT_NAMES, JOB_STATUS, STREAM_END_EVENT, type JobStatus } from "@/lib/constants";

const FLUSH_MS = 250;
const CACHED_JOBS = 5;

const cache = new Map<string, JobSnapshot>();

function remember(jobId: string, snapshot: JobSnapshot) {
  cache.delete(jobId);
  cache.set(jobId, snapshot);
  const oldest = cache.keys().next().value;
  if (cache.size > CACHED_JOBS && oldest !== undefined) cache.delete(oldest);
}

const inflight = new Map<string, Promise<JobSnapshot>>();

export function prefetchJob(jobId: string): Promise<JobSnapshot> {
  const cached = cache.get(jobId);
  if (cached) return Promise.resolve(cached);
  const pending =
    inflight.get(jobId) ??
    api
      .snapshot(jobId)
      .then((snapshot) => {
        remember(jobId, snapshot);
        return snapshot;
      })
      .finally(() => inflight.delete(jobId));
  inflight.set(jobId, pending);
  return pending;
}

type JobStream = { events: JobEvent[]; status: JobStatus };

export function useJob(jobId: string | null): JobStream {
  const [events, setEvents] = useState<JobEvent[]>([]);
  const [status, setStatus] = useState<JobStatus>(JOB_STATUS.RUNNING);
  const pending = useRef<JobEvent[]>([]);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!jobId) return;
    let source: EventSource | null = null;
    let closed = false;
    let known: JobSnapshot = cache.get(jobId) ?? { events: [], cursor: 0 };

    const flush = () => {
      timer.current = null;
      const batch = pending.current;
      if (batch.length === 0) return;
      pending.current = [];
      known = { events: [...known.events, ...batch], cursor: known.cursor + batch.length };
      remember(jobId, known);
      setEvents(known.events);
    };
    const onEvent = (message: MessageEvent<string>) => {
      pending.current.push(JSON.parse(message.data) as JobEvent);
      if (timer.current === null) timer.current = setTimeout(flush, FLUSH_MS);
    };
    const onEnd = (message: MessageEvent<string>) => {
      const { status: final } = JSON.parse(message.data) as { status: JobStatus };
      flush();
      setStatus(final);
      source?.close();
    };
    const follow = () => {
      if (closed) return;
      source = new EventSource(jobEventsUrl(jobId, known.cursor));
      for (const name of JOB_EVENT_NAMES) source.addEventListener(name, onEvent as EventListener);
      source.addEventListener(STREAM_END_EVENT, onEnd as EventListener);
      source.onerror = () => source?.close();
    };

    const start = async () => {
      if (known.cursor > 0) {
        setEvents(known.events);
      } else {
        const snapshot = await prefetchJob(jobId);
        if (closed) return;
        known = snapshot;
        setEvents(known.events);
      }
      follow();
    };
    void start().catch(() => undefined);

    return () => {
      closed = true;
      if (timer.current !== null) clearTimeout(timer.current);
      timer.current = null;
      pending.current = [];
      source?.close();
    };
  }, [jobId]);

  return { events, status };
}

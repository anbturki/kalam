"use client";

import { RotateCcw } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { api, type Job } from "@/lib/api";

export function RetryButton({ job }: { job: Job }) {
  const router = useRouter();
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const retry = async () => {
    setStarting(true);
    setError(null);
    try {
      const next = await api.retryJob(job.id);
      router.push(`/jobs/${next.id}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause));
      setStarting(false);
    }
  };

  return (
    <span className="flex items-center gap-2">
      <Button variant="outline" size="sm" disabled={starting} onClick={() => void retry()}>
        {starting ? <Spinner data-icon="inline-start" /> : <RotateCcw data-icon="inline-start" />}
        Retry
      </Button>
      {error ? <span className="text-xs text-destructive">{error}</span> : null}
    </span>
  );
}

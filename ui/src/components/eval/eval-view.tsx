"use client";

import { FlaskConical } from "lucide-react";
import { useState } from "react";

import { JobPanel } from "@/components/jobs/job-panel";
import { PageHeader } from "@/components/layout/page-header";
import { EmptyState } from "@/components/layout/empty-state";
import { OptionToggle } from "@/components/shared/option-toggle";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { useDefaults } from "@/hooks/use-defaults";
import { api, type Job } from "@/lib/api";
import { DEFAULT_MODE, EMBED_MODELS, SEARCH_MODES, type EmbedModel, type SearchMode } from "@/lib/constants";

const EVAL: Job["kind"] = "eval";

export function EvalView() {
  const [mode, setMode] = useState<SearchMode>(DEFAULT_MODE);
  const defaults = useDefaults();
  const [pickedModel, setModel] = useState<EmbedModel | null>(null);
  const model = pickedModel ?? defaults.model;
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState<string | null>(null);

  const run = async () => {
    setError(null);
    try {
      const started = await api.startJob({ kind: EVAL, mode, model });
      setJobs((current) => [...started, ...current]);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "could not start eval");
    }
  };

  return (
    <>
      <PageHeader title="Evaluate search" description="Score a search mode and model against the saved questions, which are about the four sample talks. Higher nDCG means the right passage ranks nearer the top." />
      <div className="flex flex-wrap items-center gap-4 rounded-xl border bg-card p-4">
        <OptionToggle label="Search mode" value={mode} options={SEARCH_MODES} onChange={setMode} />
        <OptionToggle label="Embedding model" value={model} options={EMBED_MODELS} onChange={setModel} />
        <Button className="ml-auto" onClick={() => void run()}>
          <FlaskConical data-icon="inline-start" />
          Run
        </Button>
      </div>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      {jobs.length === 0 ? (
        <EmptyState icon={FlaskConical} title="No scores yet" description="Pick a mode and model, then run. It takes about half a minute." />
      ) : null}
      <div className="flex flex-col gap-4">
        {jobs.map((job) => (
          <JobPanel key={job.id} jobId={job.id} />
        ))}
      </div>
    </>
  );
}

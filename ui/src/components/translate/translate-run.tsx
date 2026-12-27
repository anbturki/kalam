"use client";

import { Search, TriangleAlert } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { EditableResult } from "@/components/translate/editable-result";
import { Card, CardContent } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { useJob } from "@/hooks/use-job";
import type { JobEvent } from "@/lib/api";
import { JOB_EVENT, JOB_STATUS } from "@/lib/constants";
import { textDir } from "@/lib/bidi";

type ToolEvent = Extract<JobEvent, { event: typeof JOB_EVENT.TOOL }>;

function describe(event: ToolEvent): string {
  const { query, phrases, text } = event.arguments;
  if (typeof query === "string") return `Searched “${query}”`;
  if (Array.isArray(phrases)) return `Looked up ${phrases.join("، ")}`;
  if (typeof text === "string") return "Checked the draft against the corpus";
  return event.name;
}

export function TranslateRun({ jobId, english }: { jobId: string; english: string }) {
  const { events, status } = useJob(jobId);
  const tools = events.filter((event): event is ToolEvent => event.event === JOB_EVENT.TOOL);
  const result = events.find((event) => event.event === JOB_EVENT.RESULT);
  const failure = events.find((event) => event.event === JOB_EVENT.ERROR);
  const working = status !== JOB_STATUS.DONE && status !== JOB_STATUS.FAILED;

  return (
    <Card>
      <CardContent className="flex flex-col gap-3">
        {tools.map((event, index) => (
          <p key={index} className="flex items-center gap-2 text-sm text-muted-foreground">
            <Search className="size-3.5 shrink-0" />
            <span dir={textDir(describe(event))}>{describe(event)}</span>
            <span className="text-xs">{event.summary}</span>
          </p>
        ))}
        {working ? (
          <p className="flex items-center gap-2 text-sm text-muted-foreground">
            <Spinner />
            {tools.length ? "Writing the final version ..." : "Translating ..."}
          </p>
        ) : null}
        {result && result.event === JOB_EVENT.RESULT ? <EditableResult jobId={jobId} english={english} text={result.result} /> : null}
        {failure && failure.event === JOB_EVENT.ERROR ? (
          <Alert variant="destructive">
            <TriangleAlert />
            <AlertDescription>{failure.message}</AlertDescription>
          </Alert>
        ) : null}
      </CardContent>
    </Card>
  );
}

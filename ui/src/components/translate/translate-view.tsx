"use client";

import { History, Languages } from "lucide-react";
import { useState } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { OptionSelect } from "@/components/shared/option-select";
import { PageTabs } from "@/components/shared/page-tabs";
import { TranslateRun } from "@/components/translate/translate-run";
import { TranslationHistory } from "@/components/translate/translation-history";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { api } from "@/lib/api";
import { DESTINATIONS, type Destination } from "@/lib/constants";

const DEFAULT_DESTINATION: Destination = "doc";

export function TranslateView() {
  const [english, setEnglish] = useState("");
  const [destination, setDestination] = useState<Destination>(DEFAULT_DESTINATION);
  const [jobId, setJobId] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const start = async () => {
    setStarting(true);
    setError(null);
    try {
      const job = await api.translate(english, destination);
      setJobId(job.id);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause));
    } finally {
      setStarting(false);
    }
  };

  const form = (
    <div className="flex flex-col gap-5">
      <FieldGroup className="max-w-3xl">
        <Field>
          <FieldLabel htmlFor="english">English text</FieldLabel>
          <Textarea id="english" rows={8} value={english} onChange={(event) => setEnglish(event.target.value)} />
        </Field>
        <OptionSelect label="Where the Arabic will go" value={destination} options={DESTINATIONS} onChange={(next) => setDestination(next as Destination)} />
        <FieldDescription>Sets the direction marks: doc, teleprompter, repo or chat.</FieldDescription>
        <Button className="w-fit" disabled={starting || english.trim() === ""} onClick={() => void start()}>
          {starting ? <Spinner data-icon="inline-start" /> : <Languages data-icon="inline-start" />}
          Translate
        </Button>
      </FieldGroup>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      {jobId ? <TranslateRun key={jobId} jobId={jobId} english={english} /> : null}
    </div>
  );

  return (
    <>
      <PageHeader title="Translate" description="English into spoken Egyptian, written the way you say it. It looks things up in your videos when it is unsure." />
      <PageTabs
        tabs={[
          { value: "new", label: "Translate", icon: Languages, content: form },
          { value: "history", label: "History", icon: History, content: <TranslationHistory /> },
        ]}
      />
    </>
  );
}

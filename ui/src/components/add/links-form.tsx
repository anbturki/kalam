"use client";

import { Download, Play } from "lucide-react";
import { useState, type FormEvent } from "react";

import { OptionSelect } from "@/components/shared/option-select";
import { Button } from "@/components/ui/button";
import { Field, FieldContent, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { useDefaults } from "@/hooks/use-defaults";
import { api, type Job } from "@/lib/api";
import {
  CONCURRENCY_OPTIONS,
  EMBED_MODELS,
  LANGUAGES,
  LANGUAGE_LABELS,
  type Concurrency,
  type EmbedModel,
  type JobKind,
  type Language,
} from "@/lib/constants";

const SYNC: JobKind = "sync";
const ADD: JobKind = "add";

const PLACEHOLDER = [
  "https://www.youtube.com/watch?v=...",
  "https://www.youtube.com/playlist?list=...",
  "https://www.youtube.com/@channel/videos",
].join("\n");

function parseUrls(raw: string): string[] {
  return raw.split(/\s+/).filter((part) => part !== "");
}

type LinksFormProps = { onJob: (job: Job) => void; onError: (message: string) => void };

export function LinksForm({ onJob, onError }: LinksFormProps) {
  const [raw, setRaw] = useState("");
  const defaults = useDefaults();
  const [pickedLanguage, setLanguage] = useState<Language | null>(null);
  const [whisper, setWhisper] = useState(false);
  const [own, setOwn] = useState(false);
  const [pickedConcurrency, setConcurrency] = useState<Concurrency | null>(null);
  const [pickedModel, setModel] = useState<EmbedModel | null>(null);
  const [starting, setStarting] = useState(false);
  const urls = parseUrls(raw);
  const language = pickedLanguage ?? defaults.language;
  const concurrency = pickedConcurrency ?? defaults.concurrency;
  const model = pickedModel ?? defaults.model;

  const start = async (kind: JobKind) => {
    if (starting) return;
    setStarting(true);
    try {
      for (const job of await api.startJob({ kind, urls, language, whisper, own, model, concurrency: Number(concurrency) })) onJob(job);
    } catch (cause) {
      onError(cause instanceof Error ? cause.message : "could not start job");
    } finally {
      setStarting(false);
    }
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void start(SYNC);
  };

  return (
    <form onSubmit={submit} className="flex flex-col gap-6 rounded-xl border bg-card p-5">
      <FieldGroup>
        <Field>
          <FieldLabel htmlFor="links">Links</FieldLabel>
          <Textarea id="links" value={raw} onChange={(event) => setRaw(event.target.value)} placeholder={PLACEHOLDER} rows={4} className="font-mono text-sm" />
          <FieldDescription>
            One link per line. A video, a playlist or a whole channel works. For a channel, use its Videos tab link.
          </FieldDescription>
        </Field>
        <div className="grid gap-4 sm:grid-cols-3">
          <OptionSelect label="Spoken language" value={language} options={LANGUAGES} labels={LANGUAGE_LABELS} onChange={setLanguage} />
          <OptionSelect label="Embedding model" value={model} options={EMBED_MODELS} onChange={setModel} />
          <OptionSelect label="Videos at once" value={concurrency} options={CONCURRENCY_OPTIONS} onChange={setConcurrency} />
        </div>
        <FieldDescription>
          More videos at once is faster for a big channel. YouTube may start refusing requests at higher numbers, and the job stops after 5 failures in a row; start with 2 or 4.
        </FieldDescription>
        <Field orientation="horizontal">
          <Switch id="whisper" checked={whisper} onCheckedChange={setWhisper} />
          <FieldContent>
            <FieldLabel htmlFor="whisper">Transcribe videos that have no captions</FieldLabel>
            <FieldDescription>Downloads the audio and transcribes it with Whisper. Slower.</FieldDescription>
          </FieldContent>
        </Field>
        <Field orientation="horizontal">
          <Switch id="own" checked={own} onCheckedChange={setOwn} />
          <FieldContent>
            <FieldLabel htmlFor="own">These are my own videos</FieldLabel>
            <FieldDescription>Own videos count as the strongest evidence when translating.</FieldDescription>
          </FieldContent>
        </Field>
      </FieldGroup>
      <div className="flex flex-wrap items-center gap-2">
        <Button type="submit" disabled={urls.length === 0 || starting}>
          <Play data-icon="inline-start" />
          Sync {urls.length > 0 ? `(${urls.length})` : ""}
        </Button>
        <Button type="button" variant="outline" disabled={urls.length === 0 || starting} onClick={() => void start(ADD)}>
          <Download data-icon="inline-start" />
          Add only
        </Button>
        <span className="text-xs text-muted-foreground">Sync also indexes and embeds, so the videos are searchable right away.</span>
      </div>
    </form>
  );
}

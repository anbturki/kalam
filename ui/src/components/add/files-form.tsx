"use client";

import { FileAudio, FileText, Upload, X } from "lucide-react";
import { useState, type FormEvent } from "react";

import { OptionSelect } from "@/components/shared/option-select";
import { Button } from "@/components/ui/button";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useDefaults } from "@/hooks/use-defaults";
import { api, type Job } from "@/lib/api";
import { EMBED_MODELS, LANGUAGES, LANGUAGE_LABELS, type EmbedModel, type Language } from "@/lib/constants";

const ACCEPTED = ".srt,.vtt,.mp3,.wav,.m4a,.flac,.ogg,.mp4,.mkv,.webm,.mov";
const CAPTION_EXTENSIONS = [".srt", ".vtt"];
const BYTES_PER_MB = 1024 * 1024;

function isCaption(file: File): boolean {
  return CAPTION_EXTENSIONS.some((extension) => file.name.toLowerCase().endsWith(extension));
}

type FilesFormProps = { onJob: (job: Job) => void; onError: (message: string) => void };

export function FilesForm({ onJob, onError }: FilesFormProps) {
  const [files, setFiles] = useState<File[]>([]);
  const defaults = useDefaults();
  const [pickedLanguage, setLanguage] = useState<Language | null>(null);
  const [title, setTitle] = useState("");
  const [pickedModel, setModel] = useState<EmbedModel | null>(null);
  const language = pickedLanguage ?? defaults.language;
  const model = pickedModel ?? defaults.model;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const totalMb = files.reduce((sum, file) => sum + file.size, 0) / BYTES_PER_MB;
    if (defaults.maxUploadMb !== undefined && totalMb > defaults.maxUploadMb) {
      onError(`These files have ${Math.ceil(totalMb)} MB together. One import can have ${defaults.maxUploadMb} MB.`);
      return;
    }
    try {
      for (const job of await api.importFiles(files, language, title, model)) onJob(job);
    } catch (cause) {
      onError(cause instanceof Error ? cause.message : "could not import");
    }
  };

  const drop = (index: number) => setFiles((current) => current.filter((_, position) => position !== index));

  return (
    <form onSubmit={(event) => void submit(event)} className="flex flex-col gap-6 rounded-xl border bg-card p-5">
      <FieldGroup>
        <Field>
          <FieldLabel htmlFor="files" className="sr-only">
            Caption files (srt, vtt) or recordings (audio, video)
          </FieldLabel>
          <label
            htmlFor="files"
            className="flex cursor-pointer flex-col items-center gap-2 rounded-xl border border-dashed p-8 text-center transition-colors hover:border-primary/50 hover:bg-accent/40"
          >
            <span className="flex size-10 items-center justify-center rounded-full bg-accent text-accent-foreground">
              <Upload className="size-5" />
            </span>
            <span className="text-sm font-medium">Choose caption files or recordings</span>
            <span className="text-xs text-muted-foreground">srt and vtt captions, or audio and video that Whisper transcribes</span>
          </label>
          <Input
            id="files"
            type="file"
            multiple
            accept={ACCEPTED}
            className="sr-only"
            onChange={(event) => setFiles(Array.from(event.target.files ?? []))}
          />
        </Field>
        {files.length > 0 ? (
          <ul className="flex flex-col divide-y rounded-lg border">
            {files.map((file, index) => (
              <li key={`${file.name}-${index}`} className="flex items-center gap-3 px-3 py-2 text-sm">
                {isCaption(file) ? <FileText className="size-4 text-muted-foreground" /> : <FileAudio className="size-4 text-muted-foreground" />}
                <span className="min-w-0 flex-1 truncate">{file.name}</span>
                <span className="text-xs text-muted-foreground tabular-nums">{(file.size / BYTES_PER_MB).toFixed(1)} MB</span>
                <Button type="button" variant="ghost" size="icon-xs" aria-label={`Remove ${file.name}`} onClick={() => drop(index)}>
                  <X />
                </Button>
              </li>
            ))}
          </ul>
        ) : null}
        <div className="grid gap-4 sm:grid-cols-2">
          <OptionSelect label="Spoken language" value={language} options={LANGUAGES} labels={LANGUAGE_LABELS} onChange={setLanguage} />
          <OptionSelect label="Embedding model" value={model} options={EMBED_MODELS} onChange={setModel} />
        </div>
        <Field>
          <FieldLabel htmlFor="own-title">Title (optional)</FieldLabel>
          <Input id="own-title" value={title} onChange={(event) => setTitle(event.target.value)} />
          <FieldDescription>Defaults to the file name.</FieldDescription>
        </Field>
      </FieldGroup>
      <div>
        <Button type="submit" disabled={files.length === 0}>
          <Upload data-icon="inline-start" />
          Import {files.length > 0 ? `(${files.length})` : ""}
        </Button>
      </div>
    </form>
  );
}

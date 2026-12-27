"use client";

import { Trash2 } from "lucide-react";
import { useState } from "react";

import { OptionSelect } from "@/components/shared/option-select";
import { EpisodeScript } from "@/components/plan/episode-script";
import { ResourceSection } from "@/components/plan/resource-section";
import { StatusSelect } from "@/components/plan/status-select";
import { Button } from "@/components/ui/button";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Sheet, SheetContent, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Textarea } from "@/components/ui/textarea";
import { LEVELS, type Episode, type Level, type NewResource, type Resource } from "@/lib/plan";
import { textDir } from "@/lib/bidi";

type Draft = Pick<Episode, "title" | "level" | "problem" | "short" | "status" | "url" | "notes">;

function draftOf(episode: Episode): Draft {
  const { title, level, problem, short, status, url, notes } = episode;
  return { title, level, problem, short, status, url, notes };
}

type FormProps = {
  episode: Episode;
  resources: readonly Resource[];
  onSave: (changes: Draft) => void;
  onDelete: () => void;
  onAddResource: (resource: NewResource) => void;
  onRemoveResource: (id: string) => void;
};

function EpisodeForm({ episode, resources, onSave, onDelete, onAddResource, onRemoveResource }: FormProps) {
  const [draft, setDraft] = useState(draftOf(episode));
  const set = <K extends keyof Draft>(key: K, value: Draft[K]) => setDraft((previous) => ({ ...previous, [key]: value }));
  const text = (key: "title" | "problem" | "short" | "url" | "notes", label: string, long = false) => (
    <Field>
      <FieldLabel htmlFor={`episode-${key}`}>{label}</FieldLabel>
      {long ? (
        <Textarea id={`episode-${key}`} rows={3} dir={textDir(draft[key])} value={draft[key]} onChange={(event) => set(key, event.target.value)} />
      ) : (
        <Input id={`episode-${key}`} dir={textDir(draft[key])} value={draft[key]} onChange={(event) => set(key, event.target.value)} />
      )}
    </Field>
  );

  return (
    <>
      <div className="flex flex-1 flex-col gap-4 overflow-y-auto px-4">
        <FieldGroup>
          {text("title", "Title")}
          <div className="grid grid-cols-2 gap-3">
            <OptionSelect label="Level" value={draft.level} options={LEVELS} onChange={(level: Level) => set("level", level)} />
            <Field>
              <FieldLabel>Status</FieldLabel>
              <StatusSelect value={draft.status} onChange={(status) => set("status", status)} />
            </Field>
          </div>
          {text("problem", "The problem on the board", true)}
          {text("short", "Short idea")}
          {text("url", "YouTube link")}
          {text("notes", "Notes", true)}
        </FieldGroup>
        <EpisodeScript episode={episode} />
        <ResourceSection resources={resources} onAdd={onAddResource} onRemove={onRemoveResource} />
      </div>
      <SheetFooter className="flex-row justify-between">
        <Button variant="ghost" className="text-destructive" onClick={onDelete}>
          <Trash2 data-icon="inline-start" />
          Delete
        </Button>
        <Button disabled={draft.title.trim() === ""} onClick={() => onSave(draft)}>
          Save
        </Button>
      </SheetFooter>
    </>
  );
}

type EpisodeSheetProps = {
  episode: Episode | null;
  resources: readonly Resource[];
  onAddResource: (episodeId: string, resource: NewResource) => void;
  onRemoveResource: (id: string) => void;
  onClose: () => void;
  onSave: (id: string, changes: Draft) => void;
  onDelete: (id: string) => void;
};

export function EpisodeSheet({ episode, resources, onAddResource, onRemoveResource, onClose, onSave, onDelete }: EpisodeSheetProps) {
  return (
    <Sheet open={episode !== null} onOpenChange={(open) => !open && onClose()}>
      <SheetContent className="sm:max-w-md">
        <SheetHeader>
          <SheetTitle>Episode</SheetTitle>
        </SheetHeader>
        {episode ? (
          <EpisodeForm
            key={episode.id}
            episode={episode}
            resources={resources}
            onAddResource={(resource) => onAddResource(episode.id, resource)}
            onRemoveResource={onRemoveResource}
            onSave={(changes) => {
              onSave(episode.id, changes);
              onClose();
            }}
            onDelete={() => {
              onDelete(episode.id);
              onClose();
            }}
          />
        ) : null}
      </SheetContent>
    </Sheet>
  );
}

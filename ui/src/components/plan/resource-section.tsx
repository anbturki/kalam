"use client";

import { BookOpen, ExternalLink, FileText, GraduationCap, Link2, Plus, Quote, Search, StickyNote, Tag, Trash2, X, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { useState, type FormEvent } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { useDefaults } from "@/hooks/use-defaults";
import { api, type Passage } from "@/lib/api";
import { clock } from "@/lib/format";
import { RESOURCE_KINDS, type NewResource, type Resource } from "@/lib/plan";
import { textDir } from "@/lib/bidi";
import { httpUrl } from "@/lib/url";

const KIND_ICON: Record<string, LucideIcon> = {
  link: Link2,
  doc: FileText,
  course: GraduationCap,
  transcript: Quote,
  note: StickyNote,
};

const SEARCH_RESULTS = 5;
const SEARCH_MODE = "hybrid";

type Pair = { key: string; value: string };

function parseValue(value: string): unknown {
  try {
    return JSON.parse(value);
  } catch {
    return value;
  }
}

function toData(pairs: readonly Pair[]): Record<string, unknown> {
  return Object.fromEntries(pairs.filter((pair) => pair.key.trim() !== "").map((pair) => [pair.key.trim(), parseValue(pair.value)]));
}

function ResourceItem({ resource, onDelete }: { resource: Resource; onDelete: () => void }) {
  const Icon = KIND_ICON[resource.kind] ?? Tag;
  const videoId = typeof resource.data.video_id === "string" ? resource.data.video_id : "";
  const entries = Object.entries(resource.data).filter(([key]) => key !== "video_id");
  const start = typeof resource.data.start === "number" ? resource.data.start : null;
  const link = httpUrl(resource.url);

  return (
    <li className="flex flex-col gap-1 py-2">
      <div className="flex items-center gap-2">
        <Icon className="size-4 shrink-0 text-muted-foreground" />
        <span className="min-w-0 flex-1 truncate text-sm font-medium" dir={textDir(resource.title)}>
          {resource.title}
        </span>
        <Badge variant="outline">{resource.kind}</Badge>
        {link ? (
          <Button size="icon-xs" variant="ghost" aria-label={`Open ${resource.title}`} render={<a href={link} target="_blank" rel="noreferrer" />}>
            <ExternalLink />
          </Button>
        ) : null}
        <Button size="icon-xs" variant="ghost" aria-label={`Remove ${resource.title}`} onClick={onDelete}>
          <Trash2 />
        </Button>
      </div>
      {resource.note ? (
        <p className="line-clamp-3 text-xs text-muted-foreground" dir={textDir(resource.note)}>
          {resource.note}
        </p>
      ) : null}
      <div className="flex flex-wrap gap-1">
        {videoId ? (
          <Badge variant="secondary" render={<Link href={`/videos/${videoId}`} />}>
            <BookOpen data-icon="inline-start" />
            {videoId}
            {start === null ? "" : ` @ ${clock(start)}`}
          </Badge>
        ) : null}
        {entries
          .filter(([key]) => key !== "start" || videoId === "")
          .map(([key, value]) => (
            <Badge key={key} variant="outline">
              {key}: {typeof value === "string" ? value : JSON.stringify(value)}
            </Badge>
          ))}
      </div>
    </li>
  );
}

function PassageSearch({ onAttach }: { onAttach: (resource: NewResource) => void }) {
  const { model } = useDefaults();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Passage[] | null>(null);
  const [busy, setBusy] = useState(false);

  const find = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    try {
      setResults(await api.search(query, SEARCH_MODE, model, SEARCH_RESULTS));
    } finally {
      setBusy(false);
    }
  };

  const attach = (passage: Passage) => {
    onAttach({
      title: passage.title,
      kind: "transcript",
      url: passage.url,
      note: passage.text,
      data: { video_id: passage.video_id, start: passage.start, end: passage.end },
    });
    setResults(null);
    setQuery("");
  };

  return (
    <div className="flex flex-col gap-2">
      <form onSubmit={(event) => void find(event)} className="flex gap-2">
        <Input aria-label="Find in my transcripts" placeholder="Find in my transcripts" dir={textDir(query)} value={query} onChange={(event) => setQuery(event.target.value)} />
        <Button type="submit" size="sm" variant="outline" disabled={query.trim() === "" || busy}>
          {busy ? <Spinner data-icon="inline-start" /> : <Search data-icon="inline-start" />}
          Find
        </Button>
      </form>
      <ul className="flex flex-col divide-y rounded-lg border">
        {results?.map((passage) => (
          <li key={`${passage.video_id}-${passage.start}`} className="flex items-start gap-2 px-3 py-2">
            <div className="flex min-w-0 flex-1 flex-col gap-0.5">
              <span className="truncate text-xs font-medium" dir={textDir(passage.title)}>
                {passage.title} · {clock(passage.start)}
              </span>
              <span className="line-clamp-2 text-xs text-muted-foreground" dir={textDir(passage.text)}>
                {passage.text}
              </span>
            </div>
            <Button size="xs" variant="outline" onClick={() => attach(passage)}>
              Attach
            </Button>
          </li>
        ))}
        {results?.length === 0 ? <li className="px-3 py-2 text-xs text-muted-foreground">No passages found.</li> : null}
      </ul>
    </div>
  );
}

function AddResource({ onAdd }: { onAdd: (resource: NewResource) => void }) {
  const [kind, setKind] = useState("link");
  const [title, setTitle] = useState("");
  const [url, setUrl] = useState("");
  const [note, setNote] = useState("");
  const [pairs, setPairs] = useState<Pair[]>([]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    onAdd({ title, kind, url, note, data: toData(pairs) });
    setTitle("");
    setUrl("");
    setNote("");
    setPairs([]);
  };
  const setPair = (index: number, patch: Partial<Pair>) => setPairs((current) => current.map((pair, position) => (position === index ? { ...pair, ...patch } : pair)));

  return (
    <form onSubmit={submit} className="flex flex-col gap-2 rounded-lg border p-3">
      <div className="grid grid-cols-[8rem_1fr] gap-2">
        <Input aria-label="Resource kind" list="resource-kinds" value={kind} onChange={(event) => setKind(event.target.value)} />
        <datalist id="resource-kinds">
          {RESOURCE_KINDS.map((option) => (
            <option key={option} value={option} />
          ))}
        </datalist>
        <Input aria-label="Resource title" placeholder="Title" dir={textDir(title)} value={title} onChange={(event) => setTitle(event.target.value)} />
      </div>
      <Input aria-label="Resource link" placeholder="Link (optional)" value={url} onChange={(event) => setUrl(event.target.value)} />
      <Textarea aria-label="Resource note" placeholder="Note (optional)" rows={2} dir={textDir(note)} value={note} onChange={(event) => setNote(event.target.value)} />
      {pairs.map((pair, index) => (
        <div key={index} className="grid grid-cols-[1fr_1fr_auto] gap-2">
          <Input aria-label={`Data key ${index + 1}`} placeholder="key" value={pair.key} onChange={(event) => setPair(index, { key: event.target.value })} />
          <Input aria-label={`Data value ${index + 1}`} placeholder="value (text or JSON)" value={pair.value} onChange={(event) => setPair(index, { value: event.target.value })} />
          <Button type="button" size="icon-sm" variant="ghost" aria-label="Remove data field" onClick={() => setPairs((current) => current.filter((_, position) => position !== index))}>
            <X />
          </Button>
        </div>
      ))}
      <div className="flex justify-between">
        <Button type="button" size="sm" variant="ghost" onClick={() => setPairs((current) => [...current, { key: "", value: "" }])}>
          <Plus data-icon="inline-start" />
          Add field
        </Button>
        <Button type="submit" size="sm" disabled={title.trim() === "" || kind.trim() === ""}>
          Add resource
        </Button>
      </div>
    </form>
  );
}

type ResourceSectionProps = { resources: readonly Resource[]; onAdd: (resource: NewResource) => void; onRemove: (id: string) => void };

export function ResourceSection({ resources, onAdd, onRemove }: ResourceSectionProps) {
  return (
    <section className="flex flex-col gap-3 border-t pt-4">
      <h3 className="text-sm font-medium">Resources</h3>
      {resources.length === 0 ? <p className="text-xs text-muted-foreground">Nothing attached yet.</p> : null}
      <ul className="flex flex-col divide-y">
        {resources.map((resource) => (
          <ResourceItem key={resource.id} resource={resource} onDelete={() => onRemove(resource.id)} />
        ))}
      </ul>
      <PassageSearch onAttach={onAdd} />
      <AddResource onAdd={onAdd} />
    </section>
  );
}

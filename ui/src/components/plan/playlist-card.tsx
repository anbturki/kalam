"use client";

import { DragDropProvider } from "@dnd-kit/react";
import { isSortable, useSortable } from "@dnd-kit/react/sortable";
import { ArrowDown, ArrowUp, ExternalLink, GripVertical, Paperclip, Plus, Trash2 } from "lucide-react";
import { useRef, useState, type FormEvent } from "react";

import { StatusSelect } from "@/components/plan/status-select";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import type { PlanTreeActions } from "@/hooks/use-plan-tree";
import type { Episode, PlaylistTree } from "@/lib/plan";
import { cn } from "@/lib/utils";
import { textDir } from "@/lib/bidi";
import { httpUrl } from "@/lib/url";

type PlaylistCardProps = {
  item: PlaylistTree;
  index: number;
  count: number;
  actions: PlanTreeActions;
  resourceCounts: ReadonlyMap<string, number>;
  onOpen: (episode: Episode) => void;
};

type EpisodeRowProps = { episode: Episode; index: number; resources: number; actions: PlanTreeActions; onOpen: (episode: Episode) => void };

function EpisodeRow({ episode, index, resources, actions, onOpen }: EpisodeRowProps) {
  const [element, setElement] = useState<Element | null>(null);
  const handle = useRef<HTMLButtonElement | null>(null);
  const { isDragging } = useSortable({ id: episode.id, index, element, handle });

  return (
    <li ref={setElement} className={cn("flex items-center gap-2 bg-card px-2 py-1.5", isDragging && "opacity-60 shadow-md")}>
      <button ref={handle} type="button" aria-label={`Drag ${episode.title}`} className="cursor-grab touch-none rounded-md p-1 text-muted-foreground hover:text-foreground">
        <GripVertical className="size-4" />
      </button>
      <span className="w-6 text-xs text-muted-foreground tabular-nums">{index + 1}</span>
      <button type="button" className="min-w-0 flex-1 text-start text-sm hover:text-primary" dir={textDir(episode.title)} onClick={() => onOpen(episode)}>
        {episode.title}
      </button>
      {resources > 0 ? (
        <Badge variant="secondary">
          <Paperclip data-icon="inline-start" />
          {resources}
        </Badge>
      ) : null}
      <Badge variant={episode.level === "architect" ? "default" : "outline"}>{episode.level === "architect" ? "A" : "B"}</Badge>
      <StatusSelect value={episode.status} onChange={(status) => void actions.changeEpisode(episode.id, { status })} />
    </li>
  );
}

export function PlaylistCard({ item, index, count, actions, resourceCounts, onOpen }: PlaylistCardProps) {
  const { playlist, episodes } = item;
  const [title, setTitle] = useState("");

  const add = (event: FormEvent) => {
    event.preventDefault();
    void actions.addEpisode(playlist.id, title);
    setTitle("");
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2">
          <span dir={textDir(playlist.name)}>{playlist.name}</span>
          {playlist.kind === "topic" ? null : <Badge variant="secondary">{playlist.kind}</Badge>}
          <Badge variant="outline">{episodes.length} episodes</Badge>
        </CardTitle>
        <CardAction className="flex items-center gap-1">
          {httpUrl(playlist.url) ? (
            <Button size="icon-sm" variant="ghost" aria-label="Open playlist on YouTube" render={<a href={httpUrl(playlist.url) ?? undefined} target="_blank" rel="noreferrer" />}>
              <ExternalLink />
            </Button>
          ) : null}
          <Button size="icon-sm" variant="ghost" aria-label={`Move ${playlist.name} up`} disabled={index === 0} onClick={() => void actions.reorderPlaylists(index, index - 1)}>
            <ArrowUp />
          </Button>
          <Button size="icon-sm" variant="ghost" aria-label={`Move ${playlist.name} down`} disabled={index === count - 1} onClick={() => void actions.reorderPlaylists(index, index + 1)}>
            <ArrowDown />
          </Button>
          <Button size="icon-sm" variant="ghost" aria-label={`Delete ${playlist.name}`} onClick={() => void actions.removePlaylist(playlist.id)}>
            <Trash2 />
          </Button>
        </CardAction>
        {playlist.summary ? <p className="text-xs text-muted-foreground" dir={textDir(playlist.summary)}>{playlist.summary}</p> : null}
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <DragDropProvider
          onDragEnd={(event) => {
            if (event.canceled) return;
            const { source } = event.operation;
            if (isSortable(source) && source.initialIndex !== source.index) void actions.reorderEpisodes(playlist.id, source.initialIndex, source.index);
          }}
        >
          <ol className="flex flex-col divide-y overflow-hidden rounded-lg border">
            {episodes.map((episode, position) => (
              <EpisodeRow key={episode.id} episode={episode} index={position} resources={resourceCounts.get(episode.id) ?? 0} actions={actions} onOpen={onOpen} />
            ))}
            {episodes.length === 0 ? <li className="px-3 py-2 text-sm text-muted-foreground">No episodes yet.</li> : null}
          </ol>
        </DragDropProvider>
        <form onSubmit={add} className="flex gap-2">
          <Input aria-label={`New episode in ${playlist.name}`} placeholder="New episode title" dir={textDir(title)} value={title} onChange={(event) => setTitle(event.target.value)} />
          <Button type="submit" size="sm" variant="outline" disabled={title.trim() === ""}>
            <Plus data-icon="inline-start" />
            Add
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}

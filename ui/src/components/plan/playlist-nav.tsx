"use client";

import { Plus } from "lucide-react";
import { useState, type FormEvent } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { PlaylistTree } from "@/lib/plan";
import { cn } from "@/lib/utils";
import { textDir } from "@/lib/bidi";

type PlaylistNavProps = {
  playlists: readonly PlaylistTree[];
  selectedId: string | undefined;
  onSelect: (id: string) => void;
  onAdd: (name: string) => void;
};

export function PlaylistNav({ playlists, selectedId, onSelect, onAdd }: PlaylistNavProps) {
  const [name, setName] = useState("");

  const add = (event: FormEvent) => {
    event.preventDefault();
    onAdd(name);
    setName("");
  };

  return (
    <aside className="flex shrink-0 flex-col border-b bg-card md:w-72 md:border-r md:border-b-0">
      <div className="flex h-12 shrink-0 items-center justify-between border-b px-4">
        <span className="text-sm font-medium">Playlists</span>
        <Badge variant="outline">{playlists.length}</Badge>
      </div>
      <nav aria-label="Playlists" className="flex min-h-0 flex-1 flex-col gap-1 overflow-auto p-2">
        {playlists.map(({ playlist, episodes }) => {
          const selected = playlist.id === selectedId;
          return (
            <button
              key={playlist.id}
              type="button"
              aria-current={selected ? "true" : undefined}
              onClick={() => onSelect(playlist.id)}
              className={cn("flex items-center gap-2 rounded-lg px-3 py-2 text-start text-sm hover:bg-muted", selected && "bg-primary text-primary-foreground hover:bg-primary")}
            >
              <span className="min-w-0 flex-1 truncate" dir={textDir(playlist.name)}>
                {playlist.name}
              </span>
              <Badge variant={selected ? "secondary" : "outline"}>{episodes.length}</Badge>
            </button>
          );
        })}
        {playlists.length === 0 ? <p className="px-3 py-2 text-sm text-muted-foreground">No playlists yet.</p> : null}
      </nav>
      <form onSubmit={add} className="flex shrink-0 gap-2 border-t p-2">
        <Input aria-label="New playlist name" placeholder="New playlist name" dir={textDir(name)} value={name} onChange={(event) => setName(event.target.value)} />
        <Button type="submit" size="icon" variant="outline" aria-label="Add playlist" disabled={name.trim() === ""}>
          <Plus />
        </Button>
      </form>
    </aside>
  );
}

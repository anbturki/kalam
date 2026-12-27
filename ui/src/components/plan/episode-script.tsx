"use client";

import { Link2, ScrollText, Unlink } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { useSWRConfig } from "swr";

import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useAsync } from "@/hooks/use-async";
import { textDir } from "@/lib/bidi";
import type { Episode } from "@/lib/plan";
import { scriptHref, SCRIPTS_KEY, teleprompterApi } from "@/lib/teleprompter";

function firstLines(episode: Episode): string[] {
  return [episode.title, episode.short, episode.problem].filter((line) => line.trim() !== "");
}

export function EpisodeScript({ episode }: { episode: Episode }) {
  const { mutate } = useSWRConfig();
  const linked = useAsync(`teleprompter:episode:${episode.id}`, () => teleprompterApi.list(episode.id));
  const all = useAsync(SCRIPTS_KEY, () => teleprompterApi.list());
  const [picked, setPicked] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const script = linked.data?.[0];
  const free = (all.data ?? []).filter((item) => item.episode_id === null);

  const run = async (work: () => Promise<unknown>) => {
    try {
      setError(null);
      await work();
      await Promise.all([linked.reload(), mutate(SCRIPTS_KEY)]);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause));
    }
  };

  return (
    <section className="flex flex-col gap-3 border-t pt-4">
      <h3 className="text-sm font-medium">Teleprompter</h3>
      {script ? (
        <div className="flex items-center gap-2">
          <ScrollText className="size-4 shrink-0 text-muted-foreground" />
          <span className="min-w-0 flex-1 truncate text-sm" dir={textDir(script.title)}>
            {script.title}
          </span>
          <Button size="sm" nativeButton={false} render={<Link href={scriptHref(script.slug)} />}>
            Open
          </Button>
          <Button size="icon-sm" variant="ghost" aria-label="Unlink the script" onClick={() => void run(() => teleprompterApi.link(script.slug, null))}>
            <Unlink />
          </Button>
        </div>
      ) : (
        <div className="flex flex-col gap-2">
          <Button
            variant="outline"
            disabled={linked.loading}
            onClick={() => void run(() => teleprompterApi.create({ title: episode.title, lines: firstLines(episode), episode_id: episode.id }))}
          >
            <ScrollText data-icon="inline-start" />
            Create a script for this episode
          </Button>
          {free.length > 0 ? (
            <div className="flex gap-2">
              <Select value={picked} onValueChange={(value) => setPicked(typeof value === "string" ? value : null)}>
                <SelectTrigger className="min-w-0 flex-1" aria-label="Script to link">
                  <SelectValue placeholder="Or link an existing script" />
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {free.map((item) => (
                      <SelectItem key={item.slug} value={item.slug}>
                        <span dir={textDir(item.title)}>{item.title}</span>
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
              <Button variant="outline" disabled={picked === null} onClick={() => picked && void run(() => teleprompterApi.link(picked, episode.id))}>
                <Link2 data-icon="inline-start" />
                Link
              </Button>
            </div>
          ) : null}
        </div>
      )}
      {error ? <p className="text-xs text-destructive">{error}</p> : null}
    </section>
  );
}

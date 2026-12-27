"use client";

import { BookOpen, ListVideo, Scale } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { FullBleed } from "@/components/layout/app-shell";
import { PageHeader } from "@/components/layout/page-header";
import { EpisodeSheet } from "@/components/plan/episode-sheet";
import { PlaylistCard } from "@/components/plan/playlist-card";
import { PlaylistNav } from "@/components/plan/playlist-nav";
import { RulesList } from "@/components/plan/rules-list";
import { SourcesTable } from "@/components/plan/sources-table";
import { StatusBar } from "@/components/plan/status-bar";
import { PageTabs } from "@/components/shared/page-tabs";
import { Breadcrumb, BreadcrumbItem, BreadcrumbLink, BreadcrumbList, BreadcrumbPage, BreadcrumbSeparator } from "@/components/ui/breadcrumb";
import { Skeleton } from "@/components/ui/skeleton";
import { usePlanTree } from "@/hooks/use-plan-tree";
import type { Episode } from "@/lib/plan";
import { textDir } from "@/lib/bidi";

const TAB = { PLAYLISTS: "playlists", SOURCES: "sources", RULES: "rules" } as const;

export function SeriesPage({ seriesId }: { seriesId: string }) {
  const actions = usePlanTree(seriesId);
  const { tree } = actions;
  const [openId, setOpenId] = useState<string | null>(null);
  const [playlistId, setPlaylistId] = useState<string | null>(null);
  const [tab, setTab] = useState<string>(TAB.PLAYLISTS);

  if (actions.error && !tree) return <p className="text-sm text-destructive">{actions.error}</p>;
  if (!tree) return <Skeleton className="h-96 w-full rounded-xl" />;

  const open: Episode | null = tree.playlists.flatMap((item) => item.episodes).find((episode) => episode.id === openId) ?? null;

  const found = tree.playlists.findIndex((item) => item.playlist.id === playlistId);
  const selectedIndex = Math.max(found, 0);
  const selected = tree.playlists[selectedIndex];

  const counts = new Map<string, number>();
  for (const resource of tree.resources) counts.set(resource.episode_id, (counts.get(resource.episode_id) ?? 0) + 1);

  const selectPlaylist = (id: string) => {
    setPlaylistId(id);
    setTab(TAB.PLAYLISTS);
  };

  return (
    <FullBleed>
      <PlaylistNav playlists={tree.playlists} selectedId={selected?.playlist.id} onSelect={selectPlaylist} onAdd={(name) => void actions.addPlaylist(name)} />
      <div className="min-h-0 min-w-0 flex-1 overflow-auto">
        <div className="mx-auto flex w-full max-w-5xl flex-col gap-6 p-6">
          <Breadcrumb>
            <BreadcrumbList>
              <BreadcrumbItem>
                <BreadcrumbLink render={<Link href="/plan" />}>Plan</BreadcrumbLink>
              </BreadcrumbItem>
              <BreadcrumbSeparator />
              <BreadcrumbItem>
                <BreadcrumbPage dir={textDir(tree.series.title)}>{tree.series.title}</BreadcrumbPage>
              </BreadcrumbItem>
            </BreadcrumbList>
          </Breadcrumb>
          <PageHeader title={tree.series.title} description={tree.series.summary.split("\n")[0]} />
          <StatusBar progress={tree.progress} legend />
          {actions.error ? <p className="text-sm text-destructive">{actions.error}</p> : null}
          <PageTabs
            value={tab}
            onValueChange={setTab}
            tabs={[
              {
                value: TAB.PLAYLISTS,
                label: "Playlists",
                icon: ListVideo,
                content: selected ? (
                  <PlaylistCard key={selected.playlist.id} item={selected} index={selectedIndex} count={tree.playlists.length} actions={actions} resourceCounts={counts} onOpen={(episode) => setOpenId(episode.id)} />
                ) : (
                  <p className="text-sm text-muted-foreground">No playlists yet. Add one from the side panel.</p>
                ),
              },
              { value: TAB.SOURCES, label: "Sources", icon: BookOpen, content: <SourcesTable tree={tree} /> },
              { value: TAB.RULES, label: "Rules", icon: Scale, content: <RulesList rules={tree.series.rules} /> },
            ]}
          />
        </div>
      </div>
      <EpisodeSheet
        episode={open}
        resources={tree.resources.filter((resource) => resource.episode_id === openId)}
        onAddResource={(episodeId, resource) => void actions.addResource(episodeId, resource)}
        onRemoveResource={(id) => void actions.removeResource(id)}
        onClose={() => setOpenId(null)}
        onSave={(id, changes) => void actions.changeEpisode(id, changes)}
        onDelete={(id) => void actions.removeEpisode(id)}
      />
    </FullBleed>
  );
}

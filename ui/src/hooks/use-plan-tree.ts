"use client";

import { useCallback, useState } from "react";

import { useAsync } from "@/hooks/use-async";
import { moveItem } from "@/lib/list";
import { EPISODE_STATUSES, planApi, type Episode, type EpisodeStatus, type NewResource, type SeriesTree } from "@/lib/plan";

type EpisodeChanges = Parameters<typeof planApi.updateEpisode>[1];

function progressOf(tree: SeriesTree): Record<EpisodeStatus, number> {
  const counts = Object.fromEntries(EPISODE_STATUSES.map((status) => [status, 0])) as Record<EpisodeStatus, number>;
  for (const { episodes } of tree.playlists) for (const episode of episodes) counts[episode.status] += 1;
  return counts;
}

function withEpisode(tree: SeriesTree, id: string, change: (episode: Episode) => Episode): SeriesTree {
  const playlists = tree.playlists.map((item) => ({ ...item, episodes: item.episodes.map((e) => (e.id === id ? change(e) : e)) }));
  const next = { ...tree, playlists };
  return { ...next, progress: progressOf(next) };
}

export function usePlanTree(seriesId: string) {
  const load = useCallback(() => planApi.tree(seriesId), [seriesId]);
  const loaded = useAsync(`plan:${seriesId}`, load);
  const [local, setLocal] = useState<SeriesTree | null>(null);
  const [error, setError] = useState<string | null>(null);
  const tree = local ?? loaded.data;

  const refresh = useCallback(() => {
    void loaded.reload().then(() => setLocal(null));
  }, [loaded]);

  const attempt = async (action: () => Promise<unknown>, reload: boolean) => {
    setError(null);
    try {
      await action();
      if (reload) refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "that change did not save");
      refresh();
    }
  };

  const changeEpisode = (id: string, changes: EpisodeChanges) => {
    if (tree) setLocal(withEpisode(tree, id, (episode) => ({ ...episode, ...changes })));
    return attempt(() => planApi.updateEpisode(id, changes), false);
  };

  const reorderEpisodes = (playlistId: string, from: number, to: number) => {
    if (!tree) return Promise.resolve();
    const playlists = tree.playlists.map((item) =>
      item.playlist.id === playlistId ? { ...item, episodes: moveItem(item.episodes, from, to) } : item,
    );
    const target = playlists.find((item) => item.playlist.id === playlistId);
    setLocal({ ...tree, playlists });
    return attempt(() => planApi.orderEpisodes(playlistId, (target?.episodes ?? []).map((episode) => episode.id)), false);
  };

  const reorderPlaylists = (from: number, to: number) => {
    if (!tree) return Promise.resolve();
    const playlists = moveItem(tree.playlists, from, to);
    setLocal({ ...tree, playlists });
    return attempt(() => planApi.orderPlaylists(seriesId, playlists.map((item) => item.playlist.id)), false);
  };

  return {
    tree,
    reorderEpisodes,
    reorderPlaylists,
    error: error ?? loaded.error,
    changeEpisode,
    addPlaylist: (name: string) => attempt(() => planApi.addPlaylist(seriesId, name), true),
    removePlaylist: (id: string) => attempt(() => planApi.deletePlaylist(id), true),
    addEpisode: (playlistId: string, title: string) => attempt(() => planApi.addEpisode(playlistId, title), true),
    addResource: (episodeId: string, resource: NewResource) => attempt(() => planApi.addResource(episodeId, resource), true),
    removeResource: (id: string) => attempt(() => planApi.deleteResource(id), true),
    removeEpisode: (id: string) => attempt(() => planApi.deleteEpisode(id), true),
    updateSeries: (changes: Parameters<typeof planApi.updateSeries>[1]) => attempt(() => planApi.updateSeries(seriesId, changes), true),
  };
}

export type PlanTreeActions = ReturnType<typeof usePlanTree>;

from dataclasses import replace

from kalam.domain.plan import Episode, Playlist, PlaylistTree, Resource, Series, SeriesTree, Source


class MemoryPlanStore:
    def __init__(self) -> None:
        self.series_by_id: dict[str, Series] = {}
        self.playlists: dict[str, Playlist] = {}
        self.episodes: dict[str, Episode] = {}
        self.sources: dict[str, Source] = {}
        self.resources: dict[str, Resource] = {}

    def all_series(self) -> list[Series]:
        return list(self.series_by_id.values())

    def series(self, series_id: str) -> Series | None:
        return self.series_by_id.get(series_id)

    def series_by_title(self, title: str) -> Series | None:
        return next((series for series in self.series_by_id.values() if series.title == title), None)

    def save_series(self, series: Series) -> None:
        self.series_by_id[series.id] = series

    def delete_series(self, series_id: str) -> None:
        self.series_by_id.pop(series_id, None)
        for playlist in [p for p in self.playlists.values() if p.series_id == series_id]:
            self.delete_playlist(playlist.id)
        self.sources = {key: s for key, s in self.sources.items() if s.series_id != series_id}

    def save_tree(self, tree: SeriesTree) -> None:
        self.save_series(tree.series)
        for item in tree.playlists:
            self.save_playlist(item.playlist)
            for episode in item.episodes:
                self.save_episode(episode)
            for source in item.sources:
                self.save_source(source)
        for source in tree.loose_sources:
            self.save_source(source)

    def tree(self, series_id: str) -> SeriesTree | None:
        series = self.series_by_id.get(series_id)
        if series is None:
            return None
        playlists = sorted(
            (p for p in self.playlists.values() if p.series_id == series_id), key=lambda p: p.position
        )
        trees = tuple(
            PlaylistTree(
                playlist,
                tuple(
                    sorted(
                        (e for e in self.episodes.values() if e.playlist_id == playlist.id),
                        key=lambda e: e.position,
                    )
                ),
                tuple(s for s in self.sources.values() if s.playlist_id == playlist.id),
            )
            for playlist in playlists
        )
        loose = tuple(s for s in self.sources.values() if s.series_id == series_id and s.playlist_id is None)
        episode_ids = {e.id for tree in trees for e in tree.episodes}
        resources = tuple(
            sorted(
                (r for r in self.resources.values() if r.episode_id in episode_ids), key=lambda r: r.position
            )
        )
        return SeriesTree(series, trees, loose, resources)

    def playlist(self, playlist_id: str) -> Playlist | None:
        return self.playlists.get(playlist_id)

    def save_playlist(self, playlist: Playlist) -> None:
        self.playlists[playlist.id] = playlist

    def delete_playlist(self, playlist_id: str) -> None:
        self.playlists.pop(playlist_id, None)
        self.episodes = {key: e for key, e in self.episodes.items() if e.playlist_id != playlist_id}
        self.sources = {
            key: replace(s, playlist_id=None) if s.playlist_id == playlist_id else s
            for key, s in self.sources.items()
        }

    def order_playlists(self, series_id: str, ids: list[str]) -> None:
        for position, playlist_id in enumerate(ids):
            self.playlists[playlist_id] = replace(self.playlists[playlist_id], position=position)

    def episode(self, episode_id: str) -> Episode | None:
        return self.episodes.get(episode_id)

    def save_episode(self, episode: Episode) -> None:
        self.episodes[episode.id] = episode

    def delete_episode(self, episode_id: str) -> None:
        self.episodes.pop(episode_id, None)
        self.resources = {k: r for k, r in self.resources.items() if r.episode_id != episode_id}

    def order_episodes(self, playlist_id: str, ids: list[str]) -> None:
        for position, episode_id in enumerate(ids):
            self.episodes[episode_id] = replace(self.episodes[episode_id], position=position)

    def source(self, source_id: str) -> Source | None:
        return self.sources.get(source_id)

    def save_source(self, source: Source) -> None:
        self.sources[source.id] = source

    def delete_source(self, source_id: str) -> None:
        self.sources.pop(source_id, None)

    def episode_resources(self, episode_id: str) -> list[Resource]:
        return sorted(
            (r for r in self.resources.values() if r.episode_id == episode_id), key=lambda r: r.position
        )

    def resource(self, resource_id: str) -> Resource | None:
        return self.resources.get(resource_id)

    def save_resource(self, resource: Resource) -> None:
        self.resources[resource.id] = resource

    def delete_resource(self, resource_id: str) -> None:
        self.resources.pop(resource_id, None)

import uuid
from urllib.parse import urlparse
from collections.abc import Callable, Mapping
from dataclasses import fields, replace
from enum import Enum
from typing import Any, get_type_hints

from kalam.domain.plan import (
    Episode,
    Level,
    PlanError,
    Playlist,
    PlaylistKind,
    Resource,
    Rule,
    Series,
    SeriesTree,
    Source,
    UnknownPlanItemError,
)
from kalam.ports.plan import PlanStore

IdFactory = Callable[[], str]

LOCKED_FIELDS = frozenset({"id", "series_id", "playlist_id", "episode_id", "position"})
LINK_SCHEMES = ("http", "https")


def new_id() -> str:
    return uuid.uuid4().hex


def checked_url(value: str) -> str:
    link = value.strip()
    parsed = urlparse(link)
    if link and (parsed.scheme not in LINK_SCHEMES or not parsed.netloc):
        raise PlanError("url must start with http:// or https://")
    return link


def checked_rules(value: Any) -> tuple[Rule, ...]:
    if not isinstance(value, list | tuple) or not all(
        isinstance(rule, dict) and "rule" in rule for rule in value
    ):
        raise PlanError("rules must be a list of objects with a rule and a why")
    return tuple(Rule(str(rule["rule"]), str(rule.get("why", ""))) for rule in value)


def chosen[E: Enum](kind: type[E], value: Any) -> E:
    allowed = [member.value for member in kind]
    if value not in allowed:
        raise PlanError(f"choose one of {', '.join(allowed)}")
    return kind(value)


def coerce(item: object, name: str, value: Any) -> Any:
    if name == "url":
        return checked_url(str(value))
    if name == "rules":
        return checked_rules(value)
    if name == "data":
        if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
            raise PlanError("data must be an object with text keys")
        return dict(value)
    declared = get_type_hints(type(item)).get(name)
    if isinstance(declared, type) and issubclass(declared, Enum):
        return chosen(declared, value)
    if not isinstance(value, str):
        raise PlanError(f"{name} must be text")
    return value


def patched[T](item: T, changes: Mapping[str, Any]) -> T:
    known = {field.name for field in fields(item) if field.name not in LOCKED_FIELDS}  # type: ignore[arg-type]
    unknown = set(changes) - known
    if unknown:
        raise PlanError(f"cannot change {sorted(unknown)}; allowed: {sorted(known)}")
    try:
        return replace(item, **{name: coerce(item, name, value) for name, value in changes.items()})  # type: ignore[type-var]
    except ValueError as error:
        raise PlanError(str(error)) from error


class PlanService:
    def __init__(self, store: PlanStore, make_id: IdFactory = new_id) -> None:
        self.store = store
        self.make_id = make_id

    def all_series(self) -> list[Series]:
        return self.store.all_series()

    def tree(self, series_id: str) -> SeriesTree:
        tree = self.store.tree(series_id)
        if tree is None:
            raise UnknownPlanItemError(f"series {series_id}")
        return tree

    def create_series(
        self, title: str, summary: str = "", pace: str = "", rules: list[dict] | None = None
    ) -> Series:
        if not title.strip():
            raise PlanError("a series needs a title")
        if self.store.series_by_title(title):
            raise PlanError(f"a series called {title!r} already exists")
        series = Series(self.make_id(), title.strip(), summary, pace, coerce(None, "rules", rules or []))
        self.store.save_series(series)
        return series

    def update_series(self, series_id: str, changes: Mapping[str, Any]) -> Series:
        series = patched(self._series(series_id), changes)
        self.store.save_series(series)
        return series

    def delete_series(self, series_id: str) -> None:
        self._series(series_id)
        self.store.delete_series(series_id)

    def add_playlist(
        self,
        series_id: str,
        name: str,
        kind: str = PlaylistKind.TOPIC.value,
        summary: str = "",
        url: str = "",
    ) -> Playlist:
        tree = self.tree(series_id)
        playlist = Playlist(
            self.make_id(),
            series_id,
            name.strip(),
            chosen(PlaylistKind, kind),
            len(tree.playlists),
            summary,
            checked_url(url),
        )
        self.store.save_playlist(playlist)
        return playlist

    def update_playlist(self, playlist_id: str, changes: Mapping[str, Any]) -> Playlist:
        playlist = patched(self._playlist(playlist_id), changes)
        self.store.save_playlist(playlist)
        return playlist

    def delete_playlist(self, playlist_id: str) -> None:
        self._playlist(playlist_id)
        self.store.delete_playlist(playlist_id)

    def reorder_playlists(self, series_id: str, ids: list[str]) -> SeriesTree:
        tree = self.tree(series_id)
        self._check_order([t.playlist.id for t in tree.playlists], ids)
        self.store.order_playlists(series_id, ids)
        return self.tree(series_id)

    def add_episode(
        self,
        playlist_id: str,
        title: str,
        level: str = Level.BASICS.value,
        problem: str = "",
        short: str = "",
        notes: str = "",
    ) -> Episode:
        playlist = self._playlist(playlist_id)
        position = len(self._playlist_episodes(playlist))
        episode = Episode(
            self.make_id(),
            playlist_id,
            title.strip(),
            position,
            chosen(Level, level),
            problem,
            short,
            notes=notes,
        )
        self.store.save_episode(episode)
        return episode

    def update_episode(self, episode_id: str, changes: Mapping[str, Any]) -> Episode:
        episode = patched(self._episode(episode_id), changes)
        self.store.save_episode(episode)
        return episode

    def delete_episode(self, episode_id: str) -> None:
        self._episode(episode_id)
        self.store.delete_episode(episode_id)

    def reorder_episodes(self, playlist_id: str, ids: list[str]) -> list[Episode]:
        playlist = self._playlist(playlist_id)
        self._check_order([e.id for e in self._playlist_episodes(playlist)], ids)
        self.store.order_episodes(playlist_id, ids)
        return self._playlist_episodes(playlist)

    def move_episode(self, episode_id: str, playlist_id: str) -> Episode:
        episode = self._episode(episode_id)
        target = self._playlist(playlist_id)
        moved = replace(episode, playlist_id=playlist_id, position=len(self._playlist_episodes(target)))
        self.store.save_episode(moved)
        return moved

    def add_resource(self, episode_id: str, title: str, kind: str = "link", /, **details: Any) -> Resource:
        self._episode(episode_id)
        position = len(self.store.episode_resources(episode_id))
        resource = Resource(
            self.make_id(), episode_id, title.strip(), kind.strip() or "link", position=position
        )
        resource = patched(resource, details)
        self.store.save_resource(resource)
        return resource

    def update_resource(self, resource_id: str, changes: Mapping[str, Any]) -> Resource:
        found = self.store.resource(resource_id)
        if found is None:
            raise UnknownPlanItemError(f"resource {resource_id}")
        resource = patched(found, changes)
        self.store.save_resource(resource)
        return resource

    def delete_resource(self, resource_id: str) -> None:
        if self.store.resource(resource_id) is None:
            raise UnknownPlanItemError(f"resource {resource_id}")
        self.store.delete_resource(resource_id)

    def add_source(
        self, series_id: str, course: str, playlist_id: str | None = None, /, **details: str
    ) -> Source:
        self._series(series_id)
        if playlist_id:
            self._playlist(playlist_id)
        source = patched(Source(self.make_id(), series_id, course.strip(), playlist_id), details)
        self.store.save_source(source)
        return source

    def update_source(self, source_id: str, changes: Mapping[str, Any]) -> Source:
        found = self.store.source(source_id)
        if found is None:
            raise UnknownPlanItemError(f"source {source_id}")
        source = patched(found, changes)
        self.store.save_source(source)
        return source

    def delete_source(self, source_id: str) -> None:
        if self.store.source(source_id) is None:
            raise UnknownPlanItemError(f"source {source_id}")
        self.store.delete_source(source_id)

    def _series(self, series_id: str) -> Series:
        series = self.store.series(series_id)
        if series is None:
            raise UnknownPlanItemError(f"series {series_id}")
        return series

    def _playlist(self, playlist_id: str) -> Playlist:
        playlist = self.store.playlist(playlist_id)
        if playlist is None:
            raise UnknownPlanItemError(f"playlist {playlist_id}")
        return playlist

    def _episode(self, episode_id: str) -> Episode:
        episode = self.store.episode(episode_id)
        if episode is None:
            raise UnknownPlanItemError(f"episode {episode_id}")
        return episode

    def _playlist_episodes(self, playlist: Playlist) -> list[Episode]:
        tree = self.tree(playlist.series_id)
        found = next((t for t in tree.playlists if t.playlist.id == playlist.id), None)
        return list(found.episodes) if found else []

    @staticmethod
    def _check_order(current: list[str], requested: list[str]) -> None:
        if sorted(current) != sorted(requested):
            raise PlanError("the new order must list every existing item exactly once")

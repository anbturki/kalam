from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class EpisodeStatus(StrEnum):
    IDEA = "idea"
    OUTLINED = "outlined"
    SCRIPTED = "scripted"
    RECORDED = "recorded"
    PUBLISHED = "published"


class Level(StrEnum):
    BASICS = "basics"
    ARCHITECT = "architect"


class PlaylistKind(StrEnum):
    TOPIC = "topic"
    UMBRELLA = "umbrella"
    SHORTS = "shorts"


class SourceStatus(StrEnum):
    USED = "used"
    REPEAT = "repeat"
    DROPPED = "dropped"


@dataclass(frozen=True)
class Rule:
    rule: str
    why: str = ""


@dataclass(frozen=True)
class Series:
    id: str
    title: str
    summary: str = ""
    pace: str = ""
    rules: tuple[Rule, ...] = ()


@dataclass(frozen=True)
class Playlist:
    id: str
    series_id: str
    name: str
    kind: PlaylistKind = PlaylistKind.TOPIC
    position: int = 0
    summary: str = ""
    url: str = ""


@dataclass(frozen=True)
class Episode:
    id: str
    playlist_id: str
    title: str
    position: int = 0
    level: Level = Level.BASICS
    problem: str = ""
    short: str = ""
    status: EpisodeStatus = EpisodeStatus.IDEA
    url: str = ""
    notes: str = ""


@dataclass(frozen=True)
class Source:
    id: str
    series_id: str
    course: str
    playlist_id: str | None = None
    length: str = ""
    lessons: str = ""
    status: SourceStatus = SourceStatus.USED
    note: str = ""
    url: str = ""


@dataclass(frozen=True)
class Resource:
    id: str
    episode_id: str
    title: str
    kind: str = "link"
    url: str = ""
    note: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    position: int = 0


@dataclass(frozen=True)
class PlaylistTree:
    playlist: Playlist
    episodes: tuple[Episode, ...]
    sources: tuple[Source, ...]


@dataclass(frozen=True)
class SeriesTree:
    series: Series
    playlists: tuple[PlaylistTree, ...]
    loose_sources: tuple[Source, ...] = ()
    resources: tuple[Resource, ...] = ()

    @property
    def episodes(self) -> tuple[Episode, ...]:
        return tuple(episode for tree in self.playlists for episode in tree.episodes)

    def progress(self) -> dict[str, int]:
        counts = {status.value: 0 for status in EpisodeStatus}
        for episode in self.episodes:
            counts[episode.status.value] += 1
        return counts


class PlanError(ValueError):
    pass


class UnknownPlanItemError(PlanError):
    pass

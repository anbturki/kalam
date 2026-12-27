from dataclasses import dataclass, field
from enum import StrEnum

OWN_PREFIX = "own-"


class Collection(StrEnum):
    OWN = "own"
    REFERENCE = "reference"


class TranscriptSource(StrEnum):
    MANUAL = "manual"
    AUTO = "auto"
    WHISPER = "whisper"


@dataclass(frozen=True)
class Cue:
    start: float
    end: float
    text: str


@dataclass(frozen=True)
class VideoInfo:
    id: str
    title: str
    url: str
    channel: str
    upload_date: str
    language: str | None
    manual_langs: tuple[str, ...]
    auto_langs: tuple[str, ...]
    info_json_path: str


@dataclass(frozen=True)
class ListedVideo:
    id: str
    title: str
    duration: int | None
    views: int | None


@dataclass(frozen=True)
class Listing:
    url: str
    title: str
    channel: str
    handle: str
    videos: tuple[ListedVideo, ...]


@dataclass(frozen=True)
class TrackChoice:
    lang: str
    source: TranscriptSource


@dataclass(frozen=True)
class Transcript:
    video_id: str
    title: str
    url: str
    channel: str
    upload_date: str
    language: str
    source: TranscriptSource
    cues: tuple[Cue, ...]
    collection: Collection = Collection.REFERENCE


@dataclass(frozen=True)
class Chunk:
    video_id: str
    index: int
    start: float
    end: float
    text: str
    key: str


@dataclass(frozen=True)
class StoredChunk:
    id: int
    video_id: str
    start: float
    end: float
    text: str
    key: str


@dataclass(frozen=True)
class Passage:
    video_id: str
    title: str
    start: float
    end: float
    text: str

    @property
    def url(self) -> str:
        if self.video_id.startswith(OWN_PREFIX):
            return ""
        return f"https://youtu.be/{self.video_id}?t={int(self.start)}"


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


@dataclass(frozen=True)
class PhraseSample:
    video_id: str
    title: str
    start: float
    text: str
    collection: Collection
    source: str = ""


DEFAULT_WINDOW = 8


@dataclass(frozen=True)
class CorpusScope:
    channels: tuple[str, ...] = ()
    collection: Collection | None = None
    tags: tuple[str, ...] = ()
    sources: tuple[TranscriptSource, ...] = ()
    languages: tuple[str, ...] = ()
    speakers: tuple[str, ...] = ()


@dataclass(frozen=True)
class Sense:
    near: tuple[str, ...] = ()
    window: int = DEFAULT_WINDOW


@dataclass(frozen=True)
class Variant:
    form: str
    hits: int


@dataclass(frozen=True)
class ChannelSpread:
    channel: str
    hits: int
    videos: int


@dataclass(frozen=True)
class Spread:
    videos: int = 0
    channels: int = 0
    top_channels: tuple[ChannelSpread, ...] = ()
    by_source: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class PhraseHits:
    phrase: str
    own: int
    reference: int
    samples: tuple[PhraseSample, ...]
    spread: Spread = Spread()
    words: dict[str, int] = field(default_factory=dict)
    variants: tuple[Variant, ...] = ()

    @property
    def total(self) -> int:
        return self.own + self.reference


TOP_CHANNELS = 3
PER_THOUSAND = 1000


def per_thousand_words(hits: int, words: int) -> float:
    return round(PER_THOUSAND * hits / words, 3) if words else 0.0


def spread_of(per_video: list[tuple[str, str, str, int]]) -> Spread:
    hits: dict[str, int] = {}
    videos: dict[str, set[str]] = {}
    by_source: dict[str, int] = {}
    for channel, video_id, source, count in per_video:
        hits[channel] = hits.get(channel, 0) + count
        videos.setdefault(channel, set()).add(video_id)
        by_source[source] = by_source.get(source, 0) + count
    ranked = sorted(hits, key=lambda channel: (-hits[channel], channel))
    top = tuple(
        ChannelSpread(channel, hits[channel], len(videos[channel])) for channel in ranked[:TOP_CHANNELS]
    )
    return Spread(sum(len(ids) for ids in videos.values()), len(hits), top, by_source)

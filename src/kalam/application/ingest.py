from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from kalam.domain.captions import choose_track, spoken_language
from kalam.domain.models import Collection, Listing, Transcript, TranscriptSource, VideoInfo
from kalam.ports.media import MediaError, MediaSource
from kalam.ports.store import TranscriptStore
from kalam.ports.transcriber import Transcriber

WATCH_URL = "https://www.youtube.com/watch?v="


class Stage(StrEnum):
    INFO = "info"
    CAPTIONS = "captions"
    AUDIO = "audio"
    TRANSCRIBING = "transcribing"
    SAVING = "saving"


class OnStage(Protocol):
    def __call__(self, stage: Stage, percent: int | None = None) -> None: ...


def ignore_stage(stage: Stage, percent: int | None = None) -> None:
    return None


UNAVAILABLE_MARKERS = (
    "members on level",
    "members-only",
    "join this channel",
    "private video",
    "video unavailable",
    "this video is unavailable",
    "this video is not available",
    "has been removed",
    "has been terminated",
    "confirm your age",
)


def is_unavailable(message: str) -> bool:
    lowered = message.lower()
    return any(marker in lowered for marker in UNAVAILABLE_MARKERS)


class Outcome(StrEnum):
    STORED = "stored"
    SKIPPED = "skipped"
    NO_CAPTIONS = "no-captions"
    FAILED = "failed"
    UNAVAILABLE = "unavailable"
    REMOVED = "removed"


@dataclass(frozen=True)
class IngestResult:
    video_id: str
    title: str
    outcome: Outcome
    source: TranscriptSource | None = None
    error: str | None = None


class Ingest:
    def __init__(
        self,
        media: MediaSource,
        store: TranscriptStore,
        transcriber: Transcriber | None = None,
        collection: Collection = Collection.REFERENCE,
    ) -> None:
        self.media = media
        self.store = store
        self.transcriber = transcriber
        self.collection = collection

    def listing(self, url: str) -> Listing:
        return self.media.listing(url)

    def add_one(self, video_id: str, default_language: str, on_stage: OnStage = ignore_stage) -> IngestResult:
        if self.store.has(video_id):
            return IngestResult(video_id, video_id, Outcome.SKIPPED)
        try:
            on_stage(Stage.INFO)
            for video in self.media.videos(f"{WATCH_URL}{video_id}"):
                return self._ingest(video, default_language, on_stage)
        except MediaError as error:
            outcome = Outcome.UNAVAILABLE if is_unavailable(str(error)) else Outcome.FAILED
            return IngestResult(video_id, video_id, outcome, error=str(error))
        return IngestResult(video_id, video_id, Outcome.FAILED, error="no video info")

    def _ingest(self, video: VideoInfo, default_language: str, on_stage: OnStage) -> IngestResult:
        language = spoken_language(video) or default_language
        choice = choose_track(video)
        if choice:
            on_stage(Stage.CAPTIONS)
            cues = self.media.captions(video, choice)
            if cues:
                return self._store(video, language, choice.source, cues, on_stage)

        if self.transcriber is None:
            return IngestResult(video.id, video.title, Outcome.NO_CAPTIONS)
        on_stage(Stage.AUDIO)
        audio = self.media.audio(video, lambda percent: on_stage(Stage.AUDIO, percent))
        on_stage(Stage.TRANSCRIBING)
        cues = self.transcriber.transcribe(audio, language)
        if not cues:
            return IngestResult(video.id, video.title, Outcome.FAILED)
        return self._store(video, language, TranscriptSource.WHISPER, cues, on_stage)

    def _store(
        self, video: VideoInfo, language: str, source: TranscriptSource, cues, on_stage: OnStage
    ) -> IngestResult:
        on_stage(Stage.SAVING)
        self.store.save(
            Transcript(
                video_id=video.id,
                title=video.title,
                url=video.url,
                channel=video.channel,
                upload_date=video.upload_date,
                language=language,
                source=source,
                cues=tuple(cues),
                collection=self.collection,
            )
        )
        return IngestResult(video.id, video.title, Outcome.STORED, source)

import hashlib
from enum import StrEnum
from pathlib import Path

from kalam.application.events import Emit, EventKind
from kalam.application.ingest import Outcome
from kalam.domain.models import OWN_PREFIX, Collection, Cue, Transcript, TranscriptSource
from kalam.domain.parse import parse_vtt
from kalam.ports.store import TranscriptStore
from kalam.ports.transcriber import Transcriber

CAPTION_SUFFIXES = (".srt", ".vtt")
MEDIA_SUFFIXES = (".mp3", ".wav", ".m4a", ".flac", ".ogg", ".mp4", ".mkv", ".webm", ".mov")
ACCEPTED_SUFFIXES = CAPTION_SUFFIXES + MEDIA_SUFFIXES
HASH_BYTES = 12
READ_BLOCK = 1 << 20


class OwnFileKind(StrEnum):
    CAPTIONS = "captions"
    MEDIA = "media"


class UnsupportedFileError(ValueError):
    pass


def file_kind(path: Path) -> OwnFileKind:
    suffix = path.suffix.lower()
    if suffix in CAPTION_SUFFIXES:
        return OwnFileKind.CAPTIONS
    if suffix in MEDIA_SUFFIXES:
        return OwnFileKind.MEDIA
    raise UnsupportedFileError(f"{path.name}: use one of {', '.join(ACCEPTED_SUFFIXES)}")


def is_new_media(path: Path, store: TranscriptStore) -> bool:
    return file_kind(path) is OwnFileKind.MEDIA and not store.has(own_video_id(path))


def own_video_id(path: Path) -> str:
    digest = hashlib.sha1(usedforsecurity=False)
    with path.open("rb") as handle:
        while block := handle.read(READ_BLOCK):
            digest.update(block)
    return f"{OWN_PREFIX}{digest.hexdigest()[:HASH_BYTES]}"


def read_cues(path: Path, kind: OwnFileKind, language: str, transcriber: Transcriber) -> list[Cue]:
    if kind is OwnFileKind.CAPTIONS:
        return parse_vtt(path.read_text(encoding="utf-8", errors="replace"))
    return transcriber.transcribe(path, language)


def import_files(
    paths: list[Path],
    language: str,
    title: str | None,
    store: TranscriptStore,
    transcriber: Transcriber,
    emit: Emit,
) -> None:
    for path in paths:
        kind = file_kind(path)
        video_id = own_video_id(path)
        name = title or path.stem
        outcome, source = Outcome.SKIPPED, None
        if not store.has(video_id):
            cues = read_cues(path, kind, language, transcriber)
            outcome = Outcome.FAILED if not cues else Outcome.STORED
            if cues:
                source = TranscriptSource.MANUAL if kind is OwnFileKind.CAPTIONS else TranscriptSource.WHISPER
                store.save(
                    Transcript(video_id, name, "", "", "", language, source, tuple(cues), Collection.OWN)
                )
        emit(
            EventKind.VIDEO,
            {
                "outcome": outcome.value,
                "source": source.value if source else None,
                "video_id": video_id,
                "title": name,
            },
        )

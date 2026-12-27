from pathlib import Path

import pytest

from kalam.application.events import EventKind
from kalam.application.own_files import UnsupportedFileError, file_kind, import_files
from kalam.domain.models import OWN_PREFIX, Cue, Passage, Transcript, TranscriptSource

SRT = "1\n00:00:01,000 --> 00:00:03,000\nمرحبا بكم\n\n2\n00:00:03,500 --> 00:00:05,000\nفي الحلقة\n"


class MemoryStore:
    def __init__(self) -> None:
        self.saved: dict[str, Transcript] = {}

    def has(self, video_id: str) -> bool:
        return video_id in self.saved

    def save(self, transcript: Transcript) -> None:
        self.saved[transcript.video_id] = transcript

    def load(self, video_id: str) -> Transcript:
        return self.saved[video_id]

    def ids(self) -> list[str]:
        return sorted(self.saved)

    def stored_among(self, video_ids: list[str]) -> set[str]:
        return set(video_ids) & set(self.saved)


class FakeWhisper:
    def __init__(self) -> None:
        self.calls = 0

    def transcribe(self, audio: Path, language: str) -> list[Cue]:
        self.calls += 1
        return [Cue(0.0, 2.0, "hello")]


def run(path: Path, store: MemoryStore, whisper: FakeWhisper) -> list[dict]:
    events: list[dict] = []
    import_files([path], "ar", None, store, whisper, lambda kind, fields: events.append(fields))
    return events


def test_srt_is_stored_as_manual_without_calling_whisper(tmp_path):
    path = tmp_path / "episode.srt"
    path.write_text(SRT, encoding="utf-8")
    store, whisper = MemoryStore(), FakeWhisper()

    events = run(path, store, whisper)

    saved = next(iter(store.saved.values()))
    assert saved.video_id.startswith(OWN_PREFIX)
    assert saved.source is TranscriptSource.MANUAL
    assert saved.title == "episode"
    assert [cue.text for cue in saved.cues] == ["مرحبا بكم", "في الحلقة"]
    assert whisper.calls == 0
    assert events[0]["outcome"] == "stored"


def test_media_goes_through_whisper_and_second_import_is_skipped(tmp_path):
    path = tmp_path / "talk.mp3"
    path.write_bytes(b"audio-bytes")
    store, whisper = MemoryStore(), FakeWhisper()

    first = run(path, store, whisper)
    second = run(path, store, whisper)

    assert next(iter(store.saved.values())).source is TranscriptSource.WHISPER
    assert whisper.calls == 1
    assert [first[0]["outcome"], second[0]["outcome"]] == ["stored", "skipped"]


def test_unknown_suffix_is_rejected():
    with pytest.raises(UnsupportedFileError):
        file_kind(Path("notes.docx"))


def test_own_passages_have_no_youtube_link():
    assert Passage(f"{OWN_PREFIX}abc", "t", 1.0, 2.0, "x").url == ""
    assert Passage("abc", "t", 1.0, 2.0, "x").url == "https://youtu.be/abc?t=1"


def test_event_kind_is_video():
    assert EventKind.VIDEO.value == "video"

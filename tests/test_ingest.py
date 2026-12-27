from pathlib import Path

import pytest

from kalam.adapters.json_store import JsonTranscriptStore
from kalam.application.events import EventKind
from kalam.application.ingest import Ingest, Outcome
from kalam.application.workflows import IngestAbortedError, add_videos
from kalam.domain.models import Cue, ListedVideo, Listing, TrackChoice, TranscriptSource, VideoInfo
from kalam.ports.media import MediaError


def info(video_id, manual=(), auto=(), language="ar"):
    return VideoInfo(video_id, "title", "url", "chan", "20260101", language, tuple(manual), tuple(auto), "")


class FakeMedia:
    def __init__(self, videos, captions=None):
        self._videos = videos
        self._captions = captions or {}
        self.audio_calls = 0

    def listing(self, url):
        return Listing(
            url,
            "Chan - Videos",
            "Chan",
            "@chan",
            tuple(ListedVideo(v.id, v.title, 60, 5) for v in self._videos),
        )

    def videos(self, url):
        return [video for video in self._videos if url.endswith(video.id)]

    def captions(self, video, choice: TrackChoice):
        return self._captions.get(video.id, [])

    def audio(self, video, on_percent):
        self.audio_calls += 1
        on_percent(50)
        on_percent(100)
        return Path("x.wav")


class FakeTranscriber:
    def transcribe(self, audio, language):
        return [Cue(0.0, 1.0, "whisper text")]


def add_all(ingest):
    return [ingest.add_one(video.id, "ar") for video in ingest.listing("u").videos]


CUE = [Cue(0.0, 1.0, "caption text")]


def test_caption_is_stored_with_its_source(tmp_path):
    media = FakeMedia([info("a", manual=["ar"])], {"a": CUE})
    store = JsonTranscriptStore(tmp_path)
    results = add_all(Ingest(media, store))
    assert [r.outcome for r in results] == [Outcome.STORED]
    assert store.load("a").source is TranscriptSource.MANUAL
    assert store.load("a").cues == tuple(CUE)


def test_without_whisper_a_caption_less_video_is_reported(tmp_path):
    media = FakeMedia([info("a")])
    results = add_all(Ingest(media, JsonTranscriptStore(tmp_path)))
    assert results[0].outcome is Outcome.NO_CAPTIONS
    assert media.audio_calls == 0


def test_whisper_fills_the_gap(tmp_path):
    media = FakeMedia([info("a")])
    store = JsonTranscriptStore(tmp_path)
    results = add_all(Ingest(media, store, FakeTranscriber()))
    assert results[0].source is TranscriptSource.WHISPER
    assert store.load("a").cues[0].text == "whisper text"


def test_existing_transcript_is_skipped(tmp_path):
    media = FakeMedia([info("a", manual=["ar"])], {"a": CUE})
    store = JsonTranscriptStore(tmp_path)
    add_all(Ingest(media, store))
    assert add_all(Ingest(media, store))[0].outcome is Outcome.SKIPPED


class BrokenMedia(FakeMedia):
    def videos(self, url):
        raise MediaError("Sign in to confirm you're not a bot")


def test_a_failing_video_is_reported_and_does_not_stop_the_rest(tmp_path):
    ingest = Ingest(BrokenMedia([info("a")]), JsonTranscriptStore(tmp_path))
    result = ingest.add_one("a", "ar")
    assert result.outcome is Outcome.FAILED
    assert "not a bot" in result.error


def test_add_videos_reports_listing_then_each_video(tmp_path):
    events = []
    media = FakeMedia([info("a", manual=["ar"]), info("b", manual=["ar"])], {"a": CUE, "b": CUE})
    add_videos(
        Ingest(media, JsonTranscriptStore(tmp_path)),
        ["u"],
        "ar",
        lambda kind, fields: events.append((kind, fields)),
    )
    kinds = [kind for kind, _ in events]
    assert kinds[:2] == [EventKind.LISTING, EventKind.LISTED]
    assert kinds[-1] is EventKind.VIDEO
    assert events[1][1]["count"] == 2
    assert events[1][1]["channel"] == "Chan"
    stages = [fields["stage"] for kind, fields in events if kind is EventKind.FETCHING]
    assert stages[:3] == ["info", "captions", "saving"]
    assert events[-1][1]["index"] == 2


def test_add_videos_stops_after_repeated_failures(tmp_path):
    events = []
    media = BrokenMedia([info(str(n)) for n in range(20)])
    with pytest.raises(IngestAbortedError):
        add_videos(
            Ingest(media, JsonTranscriptStore(tmp_path)),
            ["u"],
            "ar",
            lambda kind, fields: events.append((kind, fields)),
        )
    assert sum(kind is EventKind.VIDEO for kind, _ in events) == 5
    assert events[-1][0] is EventKind.ERROR


def test_stored_videos_are_listed_once_and_not_walked_again(tmp_path):
    events = []
    store = JsonTranscriptStore(tmp_path)
    media = FakeMedia([info("a", manual=["ar"]), info("b", manual=["ar"])], {"a": CUE, "b": CUE})
    ingest = Ingest(media, store)
    ingest.add_one("a", "ar")

    add_videos(ingest, ["u"], "ar", lambda kind, fields: events.append((kind, fields)))

    assert events[1][1]["stored"] == ["a"]
    assert [f["video_id"] for kind, f in events if kind is EventKind.VIDEO] == ["b"]


MEMBERS_ONLY = (
    "ERROR: [youtube] x: This video is available to this channel's members on level: Gold (or any higher level). "
    "Join this channel to get access to members-only content"
)


class MembersOnlyMedia(FakeMedia):
    def videos(self, url):
        if any(url.endswith(video_id) for video_id in self.locked):
            raise MediaError(MEMBERS_ONLY)
        return super().videos(url)

    locked: tuple[str, ...] = ()


def test_members_only_videos_are_unavailable_not_failures_and_do_not_stop_the_channel(tmp_path):
    events = []
    ids = [f"m{n}" for n in range(8)] + ["ok"]
    media = MembersOnlyMedia([info(i, manual=["ar"]) for i in ids], {"ok": CUE})
    media.locked = tuple(ids[:8])

    add_videos(
        Ingest(media, JsonTranscriptStore(tmp_path)),
        ["u"],
        "ar",
        lambda kind, fields: events.append((kind, fields)),
    )

    outcomes = [fields["outcome"] for kind, fields in events if kind is EventKind.VIDEO]
    assert outcomes == ["unavailable"] * 8 + ["stored"]
    assert EventKind.ERROR not in [kind for kind, _ in events]


def test_a_bot_check_is_still_a_failure(tmp_path):
    result = Ingest(BrokenMedia([info("a")]), JsonTranscriptStore(tmp_path)).add_one("a", "ar")

    assert result.outcome is Outcome.FAILED


def test_many_videos_at_once_are_all_added_and_reported_once_each(tmp_path):
    ids = [f"v{n}" for n in range(12)]
    media = FakeMedia([info(i, manual=["ar"]) for i in ids], dict.fromkeys(ids, CUE))
    events = []

    add_videos(
        Ingest(media, JsonTranscriptStore(tmp_path)),
        ["u"],
        "ar",
        lambda kind, fields: events.append((kind, fields)),
        concurrency=4,
    )

    reported = sorted(fields["video_id"] for kind, fields in events if kind is EventKind.VIDEO)
    assert reported == sorted(ids)
    assert JsonTranscriptStore(tmp_path).ids() == sorted(ids)


def test_repeated_failures_stop_a_concurrent_run_and_end_it_as_aborted(tmp_path):
    media = BrokenMedia([info(str(n)) for n in range(40)])
    events = []

    with pytest.raises(IngestAbortedError):
        add_videos(
            Ingest(media, JsonTranscriptStore(tmp_path)),
            ["u"],
            "ar",
            lambda kind, fields: events.append((kind, fields)),
            concurrency=4,
        )

    started = sum(kind is EventKind.VIDEO for kind, _ in events)
    assert 5 <= started < 40
    assert sum(kind is EventKind.ERROR for kind, _ in events) == 1


def test_add_videos_reports_audio_download_percent(tmp_path):
    events = []
    add_videos(
        Ingest(FakeMedia([info("a")]), JsonTranscriptStore(tmp_path), FakeTranscriber()),
        ["u"],
        "ar",
        lambda kind, fields: events.append((kind, fields)),
    )
    audio = [
        fields["percent"]
        for kind, fields in events
        if kind is EventKind.FETCHING and fields["stage"] == "audio"
    ]
    assert audio == [None, 50, 100]


def test_download_percent_is_reported_in_coarse_steps():
    from kalam.application.ingest import Stage
    from kalam.application.workflows import worth_reporting

    last: dict[Stage, int] = {}
    reported = [p for p in range(0, 101) if worth_reporting(last, Stage.AUDIO, p)]

    assert reported == [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]


def test_an_unexpected_error_fails_that_video_not_the_whole_job(tmp_path):
    class Exploding(FakeMedia):
        def captions(self, video, choice):
            if video.id == "a":
                raise OSError("disk went away")
            return super().captions(video, choice)

    events = []
    media = Exploding([info("a", manual=["ar"]), info("b", manual=["ar"])], {"b": CUE})

    add_videos(
        Ingest(media, JsonTranscriptStore(tmp_path)),
        ["u"],
        "ar",
        lambda kind, fields: events.append((kind, fields)),
    )

    outcomes = {f["video_id"]: (f["outcome"], f["error"]) for k, f in events if k is EventKind.VIDEO}
    assert outcomes == {"a": ("failed", "disk went away"), "b": ("stored", None)}

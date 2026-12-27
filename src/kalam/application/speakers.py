from collections.abc import Callable

from kalam.domain.chunk import timed_words
from kalam.domain.models import Transcript
from kalam.domain.speakers import SPEAKER_LABELS, turns_of
from kalam.ports.speakers import SpeakerStore
from kalam.ports.store import TranscriptStore


def detect_speakers(
    transcripts: TranscriptStore, speakers: SpeakerStore, video_ids: list[str] | None = None
) -> dict[str, int]:
    """Store the turns of every video whose captions carry >> markers. Returns video id to turn count."""
    found: dict[str, int] = {}
    for video_id in video_ids or speakers.marked_videos():
        turns = turns_of(timed_words(transcripts.load(video_id)))
        if turns:
            speakers.replace_turns(video_id, turns)
            found[video_id] = len(turns)
    return found


def name_speakers(speakers: SpeakerStore, video_id: str, names: dict[str, str]) -> dict[str, str]:
    unknown = sorted(set(names) - set(SPEAKER_LABELS))
    if unknown:
        raise ValueError(f"unknown speaker labels {unknown}; use {list(SPEAKER_LABELS)}")
    if speakers.set_names(video_id, names) == 0:
        raise ValueError(f"no speaker turns for {video_id}; run detect_speakers first")
    return names


def record_turns(speakers: SpeakerStore) -> Callable[[Transcript], None]:
    def record(transcript: Transcript) -> None:
        turns = turns_of(timed_words(transcript))
        if turns:
            speakers.replace_turns(transcript.video_id, turns)

    return record

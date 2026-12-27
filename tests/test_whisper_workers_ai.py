from pathlib import Path

import kalam.adapters.whisper_workers_ai as whisper
from kalam.domain.models import Cue


def test_segment_times_are_offset_by_previous_part_durations(tmp_path, monkeypatch):
    parts = []
    for name in ("part-0000.mp3", "part-0001.mp3"):
        part = tmp_path / name
        part.write_bytes(b"audio")
        parts.append(part)
    monkeypatch.setattr(whisper, "split_audio", lambda audio, target: parts)
    replies = iter(
        [
            {
                "transcription_info": {"duration": 120.0},
                "segments": [{"start": 1.0, "end": 2.0, "text": " one "}],
            },
            {
                "transcription_info": {"duration": 30.0},
                "segments": [{"start": 0.5, "end": 3.0, "text": "two"}, {"start": 3, "end": 4, "text": " "}],
            },
        ]
    )
    bodies = []

    def post(url, body):
        bodies.append(body)
        return {"result": next(replies)}

    cues = whisper.WorkersAiWhisper(post=post, account_id="acc").transcribe(Path("a.mp3"), "ar")

    assert cues == [Cue(1.0, 2.0, "one"), Cue(120.5, 123.0, "two")]
    assert bodies[0]["language"] == "ar"
    assert bodies[0]["audio"] == "YXVkaW8="

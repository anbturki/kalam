import json

from kalam.domain.models import Cue
from kalam.domain.parse import parse_json3, parse_vtt


def test_json3_joins_segments_and_skips_empty_events():
    raw = json.dumps(
        {
            "events": [
                {"tStartMs": 1000, "dDurationMs": 2000, "segs": [{"utf8": "مرحبا "}, {"utf8": "بكم"}]},
                {"tStartMs": 3000, "dDurationMs": 500},
            ]
        }
    )
    assert parse_json3(raw) == [Cue(1.0, 3.0, "مرحبا بكم")]


def test_vtt_drops_rolling_repeats():
    raw = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\nhello there\n\n"
        "00:00:02.000 --> 00:00:03.000\nhello there\nhow are you\n\n"
    )
    assert parse_vtt(raw) == [Cue(1.0, 2.0, "hello there"), Cue(2.0, 3.0, "how are you")]


def test_vtt_strips_inline_tags():
    raw = "WEBVTT\n\n00:01.000 --> 00:02.000\n<c>one</c><00:00:01.500><c> two</c>\n"
    assert parse_vtt(raw) == [Cue(1.0, 2.0, "one two")]

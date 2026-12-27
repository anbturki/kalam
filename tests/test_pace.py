from kalam.domain.models import Cue
from kalam.domain.pace import pace_of


def test_rate_and_pauses_come_from_merged_caption_timing():
    cues = [
        Cue(0.0, 10.0, " ".join(["كلمة"] * 20)),
        Cue(10.0, 20.0, " ".join(["كلمة"] * 20)),
        Cue(21.0, 30.0, " ".join(["كلمة"] * 18)),
    ]

    pace = pace_of(cues)

    assert pace.words == 58
    assert pace.speech_seconds == 29.0
    assert pace.span_seconds == 30.0
    assert (pace.pauses, pace.pause_seconds, pace.average_pause) == (1, 1.0, 1.0)
    assert pace.words_per_minute == 120.0
    assert pace.words_per_minute_overall == 116.0


def test_overlapping_rolling_captions_are_not_double_counted_as_time():
    pace = pace_of([Cue(0.0, 6.0, "a b c"), Cue(3.0, 9.0, "d e f")])

    assert pace.speech_seconds == 9.0
    assert pace.pauses == 0


def test_no_timed_cues_gives_zero_rates():
    pace = pace_of([Cue(5.0, 5.0, "x")])

    assert (pace.words_per_minute, pace.average_pause) == (0.0, 0.0)

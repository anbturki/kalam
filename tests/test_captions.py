from kalam.domain.captions import choose_track, spoken_language
from kalam.domain.models import TrackChoice, TranscriptSource, VideoInfo


def video(language=None, manual=(), auto=()):
    return VideoInfo("id", "t", "u", "c", "20260101", language, tuple(manual), tuple(auto), "")


def test_manual_in_spoken_language_wins_over_auto():
    info = video("ar", manual=["ar", "en"], auto=["ar-orig", "ar"])
    assert choose_track(info) == TrackChoice("ar", TranscriptSource.MANUAL)


def test_translated_manual_track_is_rejected():
    info = video("ar", manual=["en"], auto=["ar-orig"])
    assert choose_track(info) == TrackChoice("ar-orig", TranscriptSource.AUTO)


def test_spoken_language_inferred_from_orig_track():
    info = video(None, auto=["ar-orig", "ar", "en"])
    assert spoken_language(info) == "ar"
    assert choose_track(info) == TrackChoice("ar-orig", TranscriptSource.AUTO)


def test_auto_translations_only_gives_none():
    assert choose_track(video("ar", auto=["en", "fr"])) is None


def test_live_chat_is_not_a_caption():
    assert choose_track(video("ar", manual=["live_chat"])) is None


def test_unknown_language_gives_none():
    assert choose_track(video(None, manual=["en"])) is None

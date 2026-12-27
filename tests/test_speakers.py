import pytest
from speaker_fakes import MemorySpeakerStore

from kalam.application.speakers import name_speakers
from kalam.domain.chunk import TimedWord
from kalam.domain.speakers import turns_of


def words(*items: tuple[str, float]) -> list[TimedWord]:
    return [TimedWord(text, start, start + 0.5) for text, start in items]


def test_turns_follow_the_change_markers_and_alternate_labels():
    heard = words(("hello", 0.0), (">>", 5.0), ("hi", 5.1), (">>", 9.0), ("ok", 9.1), ("end", 12.0))

    turns = turns_of(heard)

    assert [(t.index, t.start, t.end, t.label) for t in turns] == [
        (0, 0.0, 5.0, "A"),
        (1, 5.0, 9.0, "B"),
        (2, 9.0, 12.5, "A"),
    ]


def test_a_marker_at_the_very_start_does_not_create_an_empty_first_turn():
    turns = turns_of(words((">>", 0.2), ("hi", 0.3), (">>", 4.0), ("yo", 4.1)))

    assert [(t.label, t.start) for t in turns] == [("A", 0.2), ("B", 4.0)]


def test_no_markers_means_no_turns():
    assert turns_of(words(("a", 0.0), ("b", 1.0))) == []


def test_naming_unknown_labels_or_videos_without_turns_is_rejected():
    store = MemorySpeakerStore()

    with pytest.raises(ValueError, match="unknown speaker labels"):
        name_speakers(store, "v", {"Z": "x"})
    with pytest.raises(ValueError, match="detect_speakers"):
        name_speakers(store, "v", {"A": "host"})

from kalam.domain.chunk import chunk_transcript
from kalam.domain.models import Cue, Transcript, TranscriptSource


def transcript(cues):
    return Transcript("v", "t", "u", "c", "20260101", "en", TranscriptSource.MANUAL, tuple(cues))


def words(n, prefix="w"):
    return " ".join(f"{prefix}{i}" for i in range(n))


def test_splits_at_max_words_without_punctuation():
    chunks = chunk_transcript(transcript([Cue(0, 100, words(100))]), 15, 40)
    assert [len(c.text.split()) for c in chunks] == [40, 40, 20]


def test_prefers_sentence_end_after_min_words():
    text = words(20) + ". " + words(30, "x")
    chunks = chunk_transcript(transcript([Cue(0, 50, text)]), 15, 40)
    assert chunks[0].text.endswith(".")
    assert len(chunks[0].text.split()) == 20


def test_short_tail_merges_when_it_fits():
    text = words(20) + ". " + words(10, "x")
    chunks = chunk_transcript(transcript([Cue(0, 50, text)]), 15, 40)
    assert [len(c.text.split()) for c in chunks] == [30]


def test_short_tail_stays_separate_when_merge_would_exceed_max():
    chunks = chunk_transcript(transcript([Cue(0, 50, words(45))]), 15, 40)
    assert [len(c.text.split()) for c in chunks] == [40, 5]


def test_single_short_transcript_is_one_chunk():
    chunks = chunk_transcript(transcript([Cue(0, 5, words(5))]), 15, 40)
    assert len(chunks) == 1


def test_times_follow_the_cues_and_indices_are_sequential():
    cues = [Cue(0, 20, words(20)), Cue(20, 40, words(20, "y"))]
    chunks = chunk_transcript(transcript(cues), 15, 40)
    assert chunks[0].start == 0
    assert chunks[-1].end == 40
    assert [c.index for c in chunks] == list(range(len(chunks)))


def test_key_is_normalized_text():
    chunks = chunk_transcript(transcript([Cue(0, 5, "مَدينة، ٣")]), 1, 40)
    assert chunks[0].key == "مدينه 3"
    assert chunks[0].text == "مَدينة، ٣"


def test_empty_transcript_has_no_chunks():
    assert chunk_transcript(transcript([])) == []

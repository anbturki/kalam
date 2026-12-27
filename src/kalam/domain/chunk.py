from dataclasses import dataclass

from kalam.domain.models import Chunk, Transcript
from kalam.domain.normalize import normalize

MIN_WORDS = 15
MAX_WORDS = 40
SENTENCE_ENDINGS = (".", "?", "!", "…", "؟", "。")


@dataclass(frozen=True)
class TimedWord:
    text: str
    start: float
    end: float


def timed_words(transcript: Transcript) -> list[TimedWord]:
    words: list[TimedWord] = []
    for cue in transcript.cues:
        pieces = cue.text.split()
        step = (cue.end - cue.start) / len(pieces) if pieces else 0.0
        words += [
            TimedWord(piece, cue.start + i * step, cue.start + (i + 1) * step)
            for i, piece in enumerate(pieces)
        ]
    return words


def ends_sentence(word: TimedWord) -> bool:
    return word.text.endswith(SENTENCE_ENDINGS)


def group_words(words: list[TimedWord], min_words: int, max_words: int) -> list[list[TimedWord]]:
    groups: list[list[TimedWord]] = []
    current: list[TimedWord] = []
    for word in words:
        current.append(word)
        full = len(current) >= max_words
        natural_end = len(current) >= min_words and ends_sentence(word)
        if full or natural_end:
            groups.append(current)
            current = []
    if current and groups and len(current) < min_words and len(groups[-1]) + len(current) <= max_words:
        groups[-1] += current
    elif current:
        groups.append(current)
    return groups


def chunk_transcript(
    transcript: Transcript, min_words: int = MIN_WORDS, max_words: int = MAX_WORDS
) -> list[Chunk]:
    groups = group_words(timed_words(transcript), min_words, max_words)
    chunks = []
    for index, group in enumerate(groups):
        text = " ".join(word.text for word in group)
        chunks.append(Chunk(transcript.video_id, index, group[0].start, group[-1].end, text, normalize(text)))
    return chunks

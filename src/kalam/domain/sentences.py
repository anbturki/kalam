import re
from dataclasses import dataclass

from kalam.domain.coverage import phrase_pattern
from kalam.domain.normalize import normalize

SENTENCE_BREAK = re.compile(r"(?<=[.?!…؟。])\s+")


@dataclass(frozen=True)
class SentenceContext:
    before: tuple[str, ...]
    sentence: str
    after: tuple[str, ...]


def split_sentences(text: str) -> list[str]:
    return [part for part in SENTENCE_BREAK.split(text.strip()) if part]


def sentence_context(
    before_chunks: list[str], chunk: str, after_chunks: list[str], count: int, phrase_key: str | None = None
) -> SentenceContext:
    """Sentences around a hit. Captions without punctuation make a whole chunk one sentence."""
    earlier = [sentence for text in before_chunks for sentence in split_sentences(text)]
    own = split_sentences(chunk) or [chunk]
    later = [sentence for text in after_chunks for sentence in split_sentences(text)]
    hit = _hit_position(own, phrase_key)
    if hit is None:
        return SentenceContext(tuple(earlier[-count:]) if count else (), chunk, tuple(later[:count]))
    flat = earlier + own + later
    position = len(earlier) + hit
    return SentenceContext(
        tuple(flat[max(position - count, 0) : position]),
        own[hit],
        tuple(flat[position + 1 : position + 1 + count]),
    )


def _hit_position(sentences: list[str], phrase_key: str | None) -> int | None:
    if not phrase_key:
        return None
    pattern = re.compile(phrase_pattern(phrase_key))
    for position, sentence in enumerate(sentences):
        if pattern.search(normalize(sentence)):
            return position
    return None

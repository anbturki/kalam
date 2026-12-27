from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from kalam.domain.normalize import normalize
from kalam.domain.sentences import split_sentences

DEFAULT_TOP = 15
DEFAULT_MIN_COUNT = 3
DEFAULT_MIN_WORDS = 1
DEFAULT_MAX_WORDS = 4


@dataclass(frozen=True)
class Opener:
    size: int
    opener: str
    count: int
    videos: int
    before: str
    sentence: str
    after: str


def video_sentences(chunks: Iterable[tuple[str, str]]) -> dict[str, list[str]]:
    sentences: dict[str, list[str]] = {}
    for video_id, text in chunks:
        sentences.setdefault(video_id, []).extend(split_sentences(text))
    return sentences


def mine_openers(
    chunks: Iterable[tuple[str, str]],
    min_words: int = DEFAULT_MIN_WORDS,
    max_words: int = DEFAULT_MAX_WORDS,
    top: int = DEFAULT_TOP,
    min_count: int = DEFAULT_MIN_COUNT,
) -> list[Opener]:
    counts: Counter[tuple[int, str]] = Counter()
    videos: dict[tuple[int, str], set[str]] = {}
    first: dict[tuple[int, str], tuple[str, str, str, str]] = {}
    for video_id, sentences in video_sentences(chunks).items():
        for position, sentence in enumerate(sentences):
            words = normalize(sentence).split()
            for size in range(min_words, max_words + 1):
                if len(words) < size:
                    break
                key = (size, " ".join(words[:size]))
                counts[key] += 1
                videos.setdefault(key, set()).add(video_id)
                if key not in first:
                    before = sentences[position - 1] if position > 0 else ""
                    after = sentences[position + 1] if position + 1 < len(sentences) else ""
                    shown = " ".join(sentence.split()[:size])
                    first[key] = (shown, before, sentence, after)
    ranked: list[Opener] = []
    for size in range(min_words, max_words + 1):
        in_size = [(key, n) for key, n in counts.items() if key[0] == size and n >= min_count]
        in_size.sort(key=lambda item: (-item[1], item[0][1]))
        for key, n in in_size[:top]:
            shown, before, sentence, after = first[key]
            ranked.append(Opener(size, shown, n, len(videos[key]), before, sentence, after))
    return ranked

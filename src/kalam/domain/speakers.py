from dataclasses import dataclass

from kalam.domain.chunk import TimedWord

TURN_MARK = ">>"
SPEAKER_LABELS = ("A", "B")
MIN_FIRST_TURN_SECONDS = 1.0


@dataclass(frozen=True)
class Turn:
    index: int
    start: float
    end: float
    label: str
    name: str | None = None

    @property
    def speaker(self) -> str:
        return (self.name or self.label).lower()


def is_turn_mark(word: TimedWord) -> bool:
    return word.text.startswith(TURN_MARK)


def turns_of(words: list[TimedWord], labels: tuple[str, ...] = SPEAKER_LABELS) -> list[Turn]:
    """Speaker turns from the >> change markers in auto captions, labelled by alternation."""
    marks = [word.start for word in words if is_turn_mark(word)]
    if not marks:
        return []
    first, last = words[0].start, words[-1].end
    starts = marks if marks[0] - first < MIN_FIRST_TURN_SECONDS else [first, *marks]
    ends = [*starts[1:], last]
    return [
        Turn(index, start, end, labels[index % len(labels)])
        for index, (start, end) in enumerate(zip(starts, ends, strict=True))
        if end > start
    ]

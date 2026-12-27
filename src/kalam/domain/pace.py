from dataclasses import dataclass

from kalam.domain.models import Cue

MIN_PAUSE_SECONDS = 0.25
SECONDS_PER_MINUTE = 60


@dataclass(frozen=True)
class Pace:
    words: int = 0
    speech_seconds: float = 0.0
    span_seconds: float = 0.0
    pauses: int = 0
    pause_seconds: float = 0.0

    def plus(self, other: "Pace") -> "Pace":
        return Pace(
            self.words + other.words,
            self.speech_seconds + other.speech_seconds,
            self.span_seconds + other.span_seconds,
            self.pauses + other.pauses,
            self.pause_seconds + other.pause_seconds,
        )

    @property
    def words_per_minute(self) -> float:
        return _rate(self.words, self.speech_seconds)

    @property
    def words_per_minute_overall(self) -> float:
        return _rate(self.words, self.span_seconds)

    @property
    def average_pause(self) -> float:
        return round(self.pause_seconds / self.pauses, 2) if self.pauses else 0.0


def _rate(words: int, seconds: float) -> float:
    return round(SECONDS_PER_MINUTE * words / seconds, 1) if seconds > 0 else 0.0


def pace_of(cues: tuple[Cue, ...] | list[Cue]) -> Pace:
    """Pace from caption timing. Overlapping cues (rolling auto captions) are merged before measuring."""
    timed = sorted((cue for cue in cues if cue.end > cue.start), key=lambda cue: cue.start)
    if not timed:
        return Pace()
    spans: list[list[float]] = []
    for cue in timed:
        if spans and cue.start <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], cue.end)
        else:
            spans.append([cue.start, cue.end])
    gaps = [later[0] - earlier[1] for earlier, later in zip(spans, spans[1:], strict=False)]
    pauses = [gap for gap in gaps if gap >= MIN_PAUSE_SECONDS]
    return Pace(
        words=sum(len(cue.text.split()) for cue in timed),
        speech_seconds=sum(end - start for start, end in spans),
        span_seconds=spans[-1][1] - spans[0][0],
        pauses=len(pauses),
        pause_seconds=sum(pauses),
    )

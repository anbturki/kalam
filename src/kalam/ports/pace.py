from dataclasses import dataclass
from typing import Protocol

from kalam.domain.models import Cue, CorpusScope


@dataclass(frozen=True)
class PaceRow:
    video_id: str
    title: str
    channel: str
    source: str
    cues: tuple[Cue, ...]


class PaceSource(Protocol):
    def rows(self, scope: CorpusScope) -> list[PaceRow]: ...

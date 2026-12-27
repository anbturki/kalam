from dataclasses import dataclass, field
from enum import StrEnum

from kalam.domain.normalize import normalize


class TermStatus(StrEnum):
    DRAFT = "draft"
    LOCKED = "locked"


@dataclass(frozen=True)
class Term:
    english: str
    spoken: str
    written: str = ""
    gloss: str = ""
    status: TermStatus = TermStatus.DRAFT
    first_video: str | None = None
    avoid: tuple[str, ...] = field(default_factory=tuple)

    @property
    def key(self) -> str:
        return term_key(self.english)


def term_key(english: str) -> str:
    return normalize(english)

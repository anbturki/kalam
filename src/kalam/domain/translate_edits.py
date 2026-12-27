from dataclasses import dataclass
from enum import StrEnum


class EditSource(StrEnum):
    SUGGESTION = "suggestion"
    MANUAL = "manual"


@dataclass(frozen=True)
class TranslationEdit:
    id: str
    job_id: str
    english: str
    context: str
    from_word: str
    to_word: str
    source: EditSource
    before_text: str
    after_text: str
    created_at: str = ""


@dataclass(frozen=True)
class Suggestion:
    word: str
    note: str
    corpus: str


@dataclass(frozen=True)
class TranslationRecord:
    id: str
    english: str
    destination: str
    result: str
    created_at: str = ""

from typing import Protocol

from kalam.domain.translate_edits import TranslationRecord


class TranslationHistory(Protocol):
    def add(self, record: TranslationRecord) -> None: ...

    def remove(self, record_id: str) -> bool: ...

    def recent(self, limit: int, offset: int) -> list[TranslationRecord]: ...

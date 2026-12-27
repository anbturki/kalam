from typing import Protocol

from kalam.domain.translate_edits import TranslationEdit


class EditLog(Protocol):
    def add(self, edit: TranslationEdit) -> TranslationEdit: ...

    def remove(self, edit_id: str) -> bool: ...

    def recent(self, limit: int, job_id: str | None = None) -> list[TranslationEdit]: ...

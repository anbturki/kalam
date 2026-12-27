from dataclasses import replace

from kalam.domain.translate_edits import TranslationEdit
from kalam.ports.chat import ChatTurn

ALTERNATIVES = (
    '[{"word": "يتأخر", "note": "gets late"}, {"word": "يبطّأ", "note": "slows"}, '
    '{"word": "بيطول", "note": "same word"}, {"word": "يتأجل", "note": "postponed"}]'
)


class FakeChat:
    def __init__(self, text: str = ALTERNATIVES) -> None:
        self.text = text
        self.requests = []

    def chat(self, request):
        self.requests.append(request)
        return ChatTurn(self.text, ())


class MemoryEditLog:
    def __init__(self) -> None:
        self.edits: list[TranslationEdit] = []

    def add(self, edit: TranslationEdit) -> TranslationEdit:
        stored = replace(edit, created_at="2026-10-21T00:00:00+00:00")
        self.edits.append(stored)
        return stored

    def remove(self, edit_id: str) -> bool:
        before = len(self.edits)
        self.edits = [e for e in self.edits if e.id != edit_id]
        return len(self.edits) < before

    def recent(self, limit: int, job_id: str | None = None) -> list[TranslationEdit]:
        found = [e for e in reversed(self.edits) if job_id is None or e.job_id == job_id]
        return found[:limit]


class MemoryTranslationHistory:
    def __init__(self) -> None:
        self.records = []

    def add(self, record) -> None:
        self.records = [r for r in self.records if r.id != record.id] + [record]

    def remove(self, record_id: str) -> bool:
        before = len(self.records)
        self.records = [r for r in self.records if r.id != record_id]
        return len(self.records) < before

    def recent(self, limit: int, offset: int):
        return list(reversed(self.records))[offset : offset + limit]

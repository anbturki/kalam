import uuid

from kalam.domain.models import Collection, CorpusScope, PhraseHits, PhraseSample, Sense
from kalam.domain.workflow import RunRecord, RunStatus
from kalam.ports.llm import LlmRequest


class FakeLlm:
    def __init__(self, replies: list[str]) -> None:
        self.replies = list(replies)
        self.requests: list[LlmRequest] = []

    def complete(self, request: LlmRequest) -> str:
        self.requests.append(request)
        return self.replies.pop(0)


class FakeLexicon:
    def word_counts(self, words: list[str]) -> dict[str, int]:
        return {word: 3 for word in words if word != "سيرفرات"}

    def stem_known(self, words: list[str]) -> dict[str, bool]:
        return {}

    def phrase_hits(self, phrase: str, limit: int, scope: CorpusScope, sense: Sense) -> PhraseHits:
        sample = PhraseSample("v1", "T", 1.0, f"context for {phrase}", Collection.OWN)
        return PhraseHits(phrase, 2, 1, (sample,))

    def phrase_counts(self, phrases: list[str]) -> dict[str, int]:
        return {phrase: 1 for phrase in phrases}

    def latin_terms(self, min_count: int, min_videos: int, scope: CorpusScope) -> list[tuple[str, int, int]]:
        return []


class MemoryWorkflowStore:
    def __init__(self) -> None:
        self.defs: dict[str, dict] = {}
        self.records: dict[str, RunRecord] = {}

    def definitions(self) -> list[dict]:
        return list(self.defs.values())

    def definition(self, name: str) -> dict | None:
        return self.defs.get(name)

    def save_definition(self, raw: dict) -> None:
        self.defs[raw["name"]] = raw

    def delete_definition(self, name: str) -> None:
        self.defs.pop(name, None)
        self.records = {k: r for k, r in self.records.items() if r.workflow != name}

    def create_run(self, workflow: str, inputs: dict, run_id: str | None = None) -> str:
        run_id = run_id or uuid.uuid4().hex
        self.records[run_id] = RunRecord(run_id, workflow, inputs, RunStatus.RUNNING, [], None, "now")
        return run_id

    def update_run(self, run_id: str, status: RunStatus, steps: list[dict], result: str | None) -> None:
        old = self.records[run_id]
        self.records[run_id] = RunRecord(
            run_id, old.workflow, old.inputs, status, list(steps), result, old.created_at
        )

    def run(self, run_id: str) -> RunRecord | None:
        return self.records.get(run_id)

    def runs(self, workflow: str | None, limit: int) -> list[RunRecord]:
        return [r for r in self.records.values() if workflow in (None, r.workflow)][:limit]


SMALL_WORKFLOW = {
    "name": "small",
    "inputs": [
        {"name": "english", "type": "text"},
        {
            "name": "destination",
            "type": "choice",
            "options": ["doc", "teleprompter"],
            "default": "teleprompter",
        },
    ],
    "result": "final",
    "steps": [
        {"id": "terms", "kind": "llm", "prompt": "terms for {{english}}", "parse": "json_list"},
        {"id": "evidence", "kind": "corpus_find", "phrases": "terms"},
        {"id": "draft", "kind": "llm", "prompt": "{{english}}\n{{evidence}}", "system": "rules"},
        {"id": "cover", "kind": "corpus_cover", "text": "draft"},
        {"id": "final", "kind": "direction", "text": "draft", "destination": "destination"},
    ],
}

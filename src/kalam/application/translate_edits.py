import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass, replace

from kalam.domain.coverage import WordStatus, classify, distinct_forms, tokens
from kalam.domain.translate_edits import EditSource, Suggestion, TranslationEdit
from kalam.ports.chat import ChatClient, ChatRequest
from kalam.ports.edits import EditLog
from kalam.ports.lexicon import Lexicon

SUGGESTION_COUNT = 5
TEMPERATURE = 0.4
MAX_TOKENS = 3000
REASONING_EFFORT = "low"
UNSEEN = "new"


@dataclass(frozen=True)
class SuggestRequest:
    english: str
    arabic: str
    word: str
    context: str


class TranslationEdits:
    def __init__(self, log: EditLog, make_id: Callable[[], str] = lambda: uuid.uuid4().hex) -> None:
        self.log = log
        self.make_id = make_id

    def record(self, edit: TranslationEdit) -> TranslationEdit:
        return self.log.add(replace(edit, id=self.make_id()))

    def remove(self, edit_id: str) -> bool:
        return self.log.remove(edit_id)

    def recent(self, limit: int, job_id: str | None = None) -> list[TranslationEdit]:
        return self.log.recent(limit, job_id)


def suggest_alternatives(
    chat: ChatClient, lexicon: Lexicon, model: str, request: SuggestRequest
) -> list[Suggestion]:
    prompt = (
        f"English source:\n{request.english}\n\nSpoken Egyptian translation:\n{request.arabic}\n\n"
        f"The speaker wants a different word for «{request.word}» in this phrase:\n{request.context}\n\n"
        f"Give {SUGGESTION_COUNT} alternatives in spoken Cairo Egyptian that fit the phrase grammatically and keep "
        "its meaning. Everyday words, no formal Arabic. Reply with only a JSON array of objects "
        '{"word": "...", "note": "a few English words on how it differs"}.'
    )
    turn = chat.chat(
        ChatRequest(
            [
                {"role": "system", "content": "You help a speaker pick the right spoken Egyptian word."},
                {"role": "user", "content": prompt},
            ],
            (),
            model,
            TEMPERATURE,
            MAX_TOKENS,
            REASONING_EFFORT,
        )
    )
    options = parse_options(turn.text, request.word)
    return [Suggestion(word, note, corpus_status(lexicon, word)) for word, note in options]


def parse_options(text: str, current: str) -> list[tuple[str, str]]:
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end <= start:
        raise ValueError("the model did not return a list of alternatives")
    options: list[tuple[str, str]] = []
    for item in json.loads(text[start : end + 1]):
        word = str(item.get("word", "")).strip()
        if word and word != current and all(word != seen for seen, _ in options):
            options.append((word, str(item.get("note", "")).strip()))
    return options[:SUGGESTION_COUNT]


def corpus_status(lexicon: Lexicon, phrase: str) -> str:
    words = tokens(phrase)
    if not words:
        return UNSEEN
    forms = distinct_forms(words)
    counts, stems = lexicon.word_counts(forms), lexicon.stem_known(forms)
    statuses = {classify(word, counts, stems).status for word in words}
    if statuses == {WordStatus.OK}:
        return WordStatus.OK.value
    if WordStatus.MISSING in statuses:
        return UNSEEN
    return WordStatus.NEAR.value


__all__ = ["EditSource", "SuggestRequest", "TranslationEdits", "suggest_alternatives"]

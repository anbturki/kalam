from kalam.domain.sentences import sentence_context
from kalam.ports.index import ChunkIndex

MAX_CONTEXT = 5


def sentences_around(
    index: ChunkIndex, video_id: str, start: float, text: str, count: int, phrase_key: str | None = None
) -> dict[str, object]:
    count = max(0, min(count, MAX_CONTEXT))
    before_chunks, after_chunks = index.surrounding(video_id, start, count)
    found = sentence_context(before_chunks, text, after_chunks, count, phrase_key)
    return {"before": list(found.before), "sentence": found.sentence, "after": list(found.after)}

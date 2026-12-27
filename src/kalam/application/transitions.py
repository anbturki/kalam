from kalam.domain.models import Collection, CorpusScope, TranscriptSource
from kalam.domain.transitions import (
    DEFAULT_MAX_WORDS,
    DEFAULT_MIN_COUNT,
    DEFAULT_MIN_WORDS,
    DEFAULT_TOP,
    mine_openers,
)
from kalam.ports.lexicon import Lexicon

PUNCTUATED_SOURCES = (TranscriptSource.MANUAL,)


def mine_transitions(
    lexicon: Lexicon,
    scope: CorpusScope,
    min_words: int = DEFAULT_MIN_WORDS,
    max_words: int = DEFAULT_MAX_WORDS,
    top: int = DEFAULT_TOP,
    min_count: int = DEFAULT_MIN_COUNT,
) -> dict[str, list[dict[str, object]]]:
    chosen = (
        scope
        if scope.sources
        else CorpusScope(scope.channels, scope.collection, scope.tags, PUNCTUATED_SOURCES)
    )
    by_collection: dict[str, list[tuple[str, str]]] = {collection.value: [] for collection in Collection}
    for collection, video_id, text in lexicon.chunk_texts(chosen):
        by_collection[collection].append((video_id, text))
    return {
        collection: [
            {
                "size": found.size,
                "opener": found.opener,
                "count": found.count,
                "videos": found.videos,
                "before": found.before,
                "sentence": found.sentence,
                "after": found.after,
            }
            for found in mine_openers(chunks, min_words, max_words, top, min_count)
        ]
        for collection, chunks in by_collection.items()
        if chunks
    }

from kalam.application.ranking import POOL_SIZE, SearchMode, rank, uses_vectors
from kalam.domain.models import CorpusScope, Passage, StoredChunk
from kalam.ports.embedder import Embedder
from kalam.ports.index import ChunkIndex
from kalam.ports.vectors import VectorStore


def to_passages(chunks: list[StoredChunk], index: ChunkIndex) -> list[Passage]:
    titles = index.video_titles(sorted({chunk.video_id for chunk in chunks}))
    return [Passage(c.video_id, titles.get(c.video_id, c.video_id), c.start, c.end, c.text) for c in chunks]


SCOPE_OVERFETCH = 5


def within_scope(ids: list[int], index: ChunkIndex, scope: CorpusScope, limit: int) -> list[int]:
    if scope == CorpusScope() or not ids:
        return ids[:limit]
    allowed = index.ids_in_scope(ids, scope)
    return [chunk_id for chunk_id in ids if chunk_id in allowed][:limit]


def search(
    query: str,
    mode: SearchMode,
    index: ChunkIndex,
    vectors: VectorStore | None,
    embedder: Embedder | None,
    limit: int,
    scope: CorpusScope = CorpusScope(),
) -> list[Passage]:
    vector_ids: list[int] = []
    if uses_vectors(mode) and vectors is not None and embedder is not None:
        vector_ids = vectors.nearest(embedder.tag, embedder.embed_queries([query])[0], POOL_SIZE)
    pool = limit if scope == CorpusScope() else min(limit * SCOPE_OVERFETCH, POOL_SIZE)
    ids = within_scope(rank(mode, query, vector_ids, index, pool), index, scope, limit)
    return to_passages(index.chunks_by_id(ids), index)


def similar(
    video_id: str,
    second: float,
    index: ChunkIndex,
    vectors: VectorStore,
    model: str,
    limit: int,
    scope: CorpusScope = CorpusScope(),
) -> list[Passage]:
    anchor = index.chunk_at(video_id, second)
    if anchor is None:
        return []
    pool = limit if scope == CorpusScope() else min(limit * SCOPE_OVERFETCH, POOL_SIZE)
    ids = within_scope(vectors.neighbors(model, anchor.id, pool), index, scope, limit)
    return to_passages(index.chunks_by_id(ids), index)

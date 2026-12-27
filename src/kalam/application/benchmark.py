from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from kalam.application.ranking import POOL_SIZE, SearchMode, rank
from kalam.domain.evaluation import EvalQuery, Hit, QueryKind, Scores, first_relevant_rank, score_ranks
from kalam.domain.models import StoredChunk
from kalam.ports.embedder import Embedder
from kalam.ports.index import ChunkIndex
from kalam.ports.vectors import VectorStore

RESULT_SIZE = 10
SEARCH_THREADS = 8


@dataclass(frozen=True)
class Report:
    overall: Scores
    by_kind: dict[QueryKind, Scores]


def run_benchmark(
    queries: list[EvalQuery],
    mode: SearchMode,
    index: ChunkIndex,
    chunks: dict[int, StoredChunk],
    embedder: Embedder | None,
    vectors: VectorStore | None,
) -> Report:
    query_vectors = embedder.embed_queries([q.query for q in queries]) if embedder is not None else None
    position = {q.id: i for i, q in enumerate(queries)}

    def search_for(query: EvalQuery) -> list[Hit]:
        vector_ids: list[int] = []
        if embedder is not None and vectors is not None and query_vectors is not None:
            vector_ids = vectors.nearest(embedder.tag, query_vectors[position[query.id]], POOL_SIZE)
        ids = rank(mode, query.query, vector_ids, index, RESULT_SIZE)
        return [Hit(chunks[i].video_id, chunks[i].start, chunks[i].end) for i in ids]

    with ThreadPoolExecutor(max_workers=SEARCH_THREADS) as pool:
        hits = list(pool.map(search_for, queries))
    ranks = {q.id: first_relevant_rank(q, found) for q, found in zip(queries, hits)}
    groups: dict[QueryKind, list[int | None]] = defaultdict(list)
    for query in queries:
        groups[query.kind].append(ranks[query.id])
    return Report(
        score_ranks(list(ranks.values())), {kind: score_ranks(group) for kind, group in groups.items()}
    )

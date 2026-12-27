from enum import StrEnum

from kalam.domain.fusion import reciprocal_rank_fusion
from kalam.domain.normalize import normalize
from kalam.domain.script import has_arabic
from kalam.ports.index import ChunkIndex

POOL_SIZE = 50
KEYWORD_WEIGHT = 0.35


class SearchMode(StrEnum):
    VECTOR = "vector"
    KEYWORD = "keyword"
    HYBRID = "hybrid"


def uses_vectors(mode: SearchMode) -> bool:
    return mode is not SearchMode.KEYWORD


def uses_keywords(mode: SearchMode, query: str) -> bool:
    if mode is SearchMode.KEYWORD:
        return True
    return mode is SearchMode.HYBRID and has_arabic(query)


def rank(mode: SearchMode, query: str, vector_ids: list[int], index: ChunkIndex, limit: int) -> list[int]:
    rankings: list[list[int]] = []
    weights: list[float] = []
    if uses_vectors(mode):
        rankings.append(vector_ids)
        weights.append(1.0)
    if uses_keywords(mode, query):
        rankings.append(index.keyword_ranking(normalize(query), POOL_SIZE))
        weights.append(KEYWORD_WEIGHT)
    return reciprocal_rank_fusion(rankings, limit, weights=weights)

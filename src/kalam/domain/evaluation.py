import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

RELEVANCE_SLACK_SECONDS = 30.0
RECALL_CUTOFFS = (5, 10)
NDCG_CUTOFF = 10


class QueryKind(StrEnum):
    PARAPHRASE_EN = "paraphrase_en"
    EGYPTIAN = "egyptian"
    TECH_TERM = "tech_term"


@dataclass(frozen=True)
class EvalQuery:
    id: str
    kind: QueryKind
    query: str
    video_id: str
    start: float
    end: float


@dataclass(frozen=True)
class Hit:
    video_id: str
    start: float
    end: float


@dataclass(frozen=True)
class Scores:
    recall_at_5: float
    recall_at_10: float
    ndcg_at_10: float


Search = Callable[[str], list[Hit]]


def is_relevant(query: EvalQuery, hit: Hit) -> bool:
    if hit.video_id != query.video_id:
        return False
    return (
        hit.start <= query.end + RELEVANCE_SLACK_SECONDS and hit.end >= query.start - RELEVANCE_SLACK_SECONDS
    )


def first_relevant_rank(query: EvalQuery, hits: list[Hit]) -> int | None:
    for rank, hit in enumerate(hits, start=1):
        if is_relevant(query, hit):
            return rank
    return None


def score_ranks(ranks: list[int | None]) -> Scores:
    """Each query has one target passage, so nDCG@10 reduces to 1/log2(rank+1) of the first hit."""
    total = len(ranks) or 1
    recall5, recall10 = (
        sum(1 for rank in ranks if rank is not None and rank <= cutoff) / total for cutoff in RECALL_CUTOFFS
    )
    ndcg = sum(1 / math.log2(rank + 1) for rank in ranks if rank is not None and rank <= NDCG_CUTOFF)
    return Scores(recall5, recall10, ndcg / total)


def score(queries: list[EvalQuery], search: Search) -> Scores:
    return score_ranks([first_relevant_rank(query, search(query.query)) for query in queries])


def load_queries(path: Path) -> list[EvalQuery]:
    rows = (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    return [EvalQuery(**{**row, "kind": QueryKind(row["kind"])}) for row in rows]

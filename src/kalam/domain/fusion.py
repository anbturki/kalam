RRF_K = 60


def reciprocal_rank_fusion(
    rankings: list[list[int]], limit: int, k: int = RRF_K, weights: list[float] | None = None
) -> list[int]:
    weight_for = weights or [1.0] * len(rankings)
    scores: dict[int, float] = {}
    for ranking, weight in zip(rankings, weight_for):
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + weight / (k + rank)
    return sorted(scores, key=lambda item: scores[item], reverse=True)[:limit]

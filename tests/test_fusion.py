from kalam.domain.fusion import reciprocal_rank_fusion


def test_item_ranked_by_both_lists_wins():
    assert reciprocal_rank_fusion([[1, 2, 3], [3, 4, 1]], 3)[:2] == [1, 3]


def test_limit_and_single_ranking():
    assert reciprocal_rank_fusion([[5, 6, 7]], 2) == [5, 6]


def test_empty_rankings():
    assert reciprocal_rank_fusion([[], []], 5) == []


def test_lower_weight_ranking_yields_to_the_stronger_one():
    assert reciprocal_rank_fusion([[1, 2], [2, 1]], 2, weights=[1.0, 0.2]) == [1, 2]

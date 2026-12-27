import json

import pytest

from kalam.application.own_files import own_video_id
from kalam.config import RESOURCES
from kalam.domain.evaluation import EvalQuery, Hit, QueryKind, is_relevant, load_queries, score
from kalam.setup.content import sample_talks

QUERY = EvalQuery("q1", QueryKind.EGYPTIAN, "x", "v1", 100.0, 130.0)


def test_hit_overlapping_target_is_relevant():
    assert is_relevant(QUERY, Hit("v1", 120, 150))


def test_hit_within_slack_is_relevant_and_beyond_is_not():
    assert is_relevant(QUERY, Hit("v1", 155, 170))
    assert not is_relevant(QUERY, Hit("v1", 170, 190))


def test_other_video_is_never_relevant():
    assert not is_relevant(QUERY, Hit("v2", 100, 130))


def test_score_uses_rank_of_first_relevant_hit():
    miss, hit = Hit("v9", 0, 1), Hit("v1", 100, 130)
    scores = score([QUERY], lambda _: [miss, miss, hit])
    assert scores.recall_at_5 == 1.0
    assert scores.ndcg_at_10 == pytest.approx(0.5)


def test_hit_outside_cutoff_counts_for_neither():
    miss, hit = Hit("v9", 0, 1), Hit("v1", 100, 130)
    scores = score([QUERY], lambda _: [miss] * 7 + [hit])
    assert (scores.recall_at_5, scores.recall_at_10) == (0.0, 1.0)


def test_load_queries_reads_jsonl(tmp_path):
    path = tmp_path / "q.jsonl"
    path.write_text(json.dumps({**QUERY.__dict__, "kind": "egyptian"}) + "\n")
    assert load_queries(path) == [QUERY]


def test_the_questions_that_come_with_kalam_are_about_the_sample_talks():
    queries = load_queries(RESOURCES / "eval" / "queries.jsonl")
    assert len({query.id for query in queries}) == len(queries)
    assert {query.video_id for query in queries} == {own_video_id(talk.path) for talk in sample_talks()}

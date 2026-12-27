from kalam.adapters.postgres.lexicon import COUNTS_BY_COLLECTION
from kalam.adapters.postgres.scope import scoped
from kalam.domain.models import Collection, CorpusScope


def test_empty_scope_adds_no_filter():
    statement, params = scoped(COUNTS_BY_COLLECTION, CorpusScope(), "reference")

    assert "channels" not in str(statement)
    assert params == {"reference": "reference"}


def test_scope_filters_become_bound_parameters():
    scope = CorpusScope(("Podcast",), Collection.OWN, ("tech", "scripted", "tech"))

    statement, params = scoped(COUNTS_BY_COLLECTION, scope, "reference")

    assert params["channels"] == ["Podcast"]
    assert params["collection"] == "own"
    assert params["tags"] == ["scripted", "tech"]
    assert params["tag_count"] == 2
    assert "Podcast" not in str(statement)


def test_search_keeps_ranked_order_and_drops_chunks_outside_the_scope():
    from kalam.application.search import within_scope

    class Index:
        def ids_in_scope(self, ids, scope):
            return {2, 4}

    assert within_scope([5, 4, 3, 2, 1], Index(), CorpusScope(channels=("x",)), 5) == [4, 2]
    assert within_scope([5, 4, 3], Index(), CorpusScope(), 2) == [5, 4]

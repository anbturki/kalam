from kalam.application.ranking import SearchMode, uses_keywords
from kalam.domain.script import has_arabic


def test_arabic_script_detection():
    assert has_arabic("ازاي اذاكر")
    assert not has_arabic("how to study")


def test_hybrid_skips_keywords_for_latin_queries():
    assert not uses_keywords(SearchMode.HYBRID, "how to study")
    assert uses_keywords(SearchMode.HYBRID, "ازاي اذاكر")
    assert uses_keywords(SearchMode.KEYWORD, "how to study")
    assert not uses_keywords(SearchMode.VECTOR, "ازاي اذاكر")

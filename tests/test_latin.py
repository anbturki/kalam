from kalam.domain.latin import is_term


def test_function_words_and_fragments_are_not_terms():
    assert not any(is_term(word) for word in ["the", "of", "de", "s", "a", "okay"])


def test_tech_words_are_terms():
    assert all(is_term(word) for word in ["cache", "server", "api", "c++"])

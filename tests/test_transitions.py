from kalam.domain.transitions import mine_openers

CHUNKS = [
    ("a", "طب ازاي؟ المشكلة هنا كانت إن السيرفر وقع. طب ازاي نحلها؟"),
    ("b", "كلام عادي. طب ازاي بقى؟ وهنا بييجي دور مين؟"),
    ("c", "طب ازاي نبدأ؟ حاجة تانية خالص."),
]


def test_openers_are_ranked_per_size_with_context_and_video_spread():
    found = mine_openers(CHUNKS, min_words=2, max_words=2, top=3, min_count=3)

    assert [(o.opener, o.count, o.videos) for o in found] == [("طب ازاي؟", 4, 3)]


def test_example_carries_the_neighbouring_sentences():
    found = mine_openers(CHUNKS, min_words=2, max_words=2, min_count=2)
    top = found[0]

    assert top.sentence.startswith("طب ازاي")
    assert top.after != "" or top.before != ""


def test_rare_openers_are_dropped():
    assert mine_openers(CHUNKS, min_words=3, max_words=3, min_count=3) == []

from kalam.domain.normalize import normalize
from kalam.domain.sentences import sentence_context, split_sentences


def test_split_sentences_breaks_after_terminal_punctuation():
    assert split_sentences("طب ازاي؟ المشكلة هنا. وبعدين!") == ["طب ازاي؟", "المشكلة هنا.", "وبعدين!"]


def test_context_is_taken_around_the_sentence_that_holds_the_phrase():
    before = ["أول جملة. تانية جملة."]
    chunk = "الدفع كان كاش. وبعدين اتغير الوضع."
    after = ["جملة بعدها. وأخيرة."]

    found = sentence_context(before, chunk, after, 2, normalize("كاش"))

    assert found.sentence == "الدفع كان كاش."
    assert found.before == ("أول جملة.", "تانية جملة.")
    assert found.after == ("وبعدين اتغير الوضع.", "جملة بعدها.")


def test_unpunctuated_chunk_is_one_sentence_and_neighbours_are_whole_chunks():
    found = sentence_context(["قبل"], "كلام فيه كاش من غير نقط", ["بعد"], 1, normalize("كاش"))

    assert (found.before, found.sentence, found.after) == (("قبل",), "كلام فيه كاش من غير نقط", ("بعد",))


def test_without_a_phrase_the_whole_chunk_is_the_hit():
    found = sentence_context(["أ. ب."], "ج. د.", ["ه. و."], 1)

    assert (found.before, found.sentence, found.after) == (("ب.",), "ج. د.", ("ه.",))

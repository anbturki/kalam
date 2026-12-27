import re

from kalam.domain.coverage import WordStatus, classify, distinct_forms, forms, phrase_pattern, tokens


def test_direction_marks_and_punctuation_are_ignored():
    assert tokens("\u2067الـ cloud، أو الكلاود.\u2069 / تمام") == ["ال", "cloud", "او", "الكلاود", "تمام"]


def test_forms_strip_prefix_and_article():
    assert forms("والبرنامج") == ["والبرنامج", "البرنامج", "برنامج"]
    assert forms("كلام") == ["كلام", "لام"]


def test_status_ok_near_missing():
    counts = {"برنامج": 2, "يركز": 1}
    stems = {"يركزوا": True}
    assert classify("البرنامج", counts, stems).status is WordStatus.OK
    assert classify("يركزوا", counts, stems).status is WordStatus.NEAR
    assert classify("سيرفرات", counts, stems).status is WordStatus.MISSING


def test_distinct_forms_cover_every_word_once():
    assert distinct_forms(["والبرنامج", "برنامج"]) == ["البرنامج", "برنامج", "رنامج", "والبرنامج"]


def test_phrase_pattern_allows_attached_particles_but_not_longer_words():
    pattern = re.compile(phrase_pattern("برنامج جديد"))
    assert pattern.search("هذا البرنامج جديد قوي")
    assert pattern.search("وبرنامج جديد")
    assert not pattern.search("برنامجي جديد")


def test_variant_pattern_matches_every_spelling_the_key_folds_together():
    from kalam.domain.coverage import variant_pattern

    pattern = re.compile(variant_pattern("ازاي"))

    forms = [m.group(1) for m in pattern.finditer("ازاي وإزاي بإزّاي ثم ازايك")]

    assert forms == ["ازاي", "وإزاي", "بإزّاي"]

from kalam.domain.normalize import normalize


def test_alef_yeh_and_teh_marbuta_fold():
    assert normalize("أإآ") == "ااا"
    assert normalize("مدينة") == normalize("مدينه")
    assert normalize("على") == normalize("علي")


def test_diacritics_and_tatweel_removed():
    assert normalize("مَرْحَبًا") == "مرحبا"
    assert normalize("مــرحبا") == "مرحبا"


def test_digits_case_and_punctuation():
    assert normalize("٣٥ ألف، OK!") == "35 الف ok"
    assert normalize("۱۲۳") == "123"


def test_presentation_forms_fold_via_nfkc():
    assert normalize("ﻻ") == "لا"

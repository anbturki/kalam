from kalam.domain.chunk import TimedWord
from kalam.domain.recording_diff import DiffKind, compare_script


def words(text: str) -> list[TimedWord]:
    return [TimedWord(word, float(i), i + 0.5) for i, word in enumerate(text.split())]


def test_mishearing_is_listed_on_its_script_line():
    script = "النهارده هنتكلم عن LLM\nوبعدين نشوف الكاش"
    heard = words("النهارده هنتكلم عن اللم وبعدين نشوف الكاش")

    result = compare_script(script, heard)

    assert [(d.line, d.kind, d.script, d.heard) for d in result.differences] == [
        (1, DiffKind.HEARD_AS, "LLM", "اللم")
    ]
    assert result.differences[0].at == 3.0


def test_missing_and_added_words_are_reported():
    script = "اول كلمة تانية\nتالتة رابعة"
    heard = words("اول تانية زيادة تالتة رابعة")

    kinds = [(d.line, d.kind, d.script, d.heard) for d in compare_script(script, heard).differences]

    assert kinds == [(1, DiffKind.NOT_HEARD, "كلمة", ""), (1, DiffKind.ADDED, "", "زيادة")]


def test_identical_text_has_no_differences():
    result = compare_script("كلام تمام", words("كلام تمام"))

    assert result.differences == () and result.match_percent == 100.0
